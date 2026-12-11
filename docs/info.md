<!---
This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

A tiny **Vision Transformer (ViT)** recognises a handwritten digit (0 to 9). You draw the digit on a web
page on the PC. The page sends it over a UART, and the chip shows the answer on the 7-segment display and
sends it back as an ASCII character.

### The network

The drawing is reduced to 16 × 16 black and white pixels, the same way MNIST digits are prepared. It is
cut into 16 patches of 4 × 4 pixels, and each patch is one **token**.

| Step | Computation (integers only) |
|---|---|
| Patch + position embedding, 16 channels | h[t][j] = ReLU( Σ_k We[j][k]·p[t][k] + R[row t][j] + C[col t][j] ) |
| Attention score of the CLS query for token t | s_t = clamp((u · h_t + su) >> 5, 0, 4) |
| Value, 8 channels | v[t][i] = clamp((M[i] · h_t + bv[i]) >> 2, −8, 7) |
| Softmax in base 2 | weight 2^s_t; the CLS token adds weight 1 and value 0 |
| Classifier on the CLS output | logit[c] = Σ_t 2^s_t · (b[c] + G[c] · v_t) + b[c] |
| Answer | argmax over the 10 classes |

This is a one-layer ViT read out through its CLS token. Only the CLS token's output is used, so the
chip computes attention for the CLS query alone. The usual softmax divides by W = Σ 2^s. That divisor
is the same for all 10 classes, so it does not change the argmax and the chip leaves it out:
logit[c] = W · (b[c] + G[c] · A / W).

Weights are 4 to 7 bit integers, about 3,300 bits in all, stored as logic. The network was trained on
MNIST with quantisation-aware training. It recognises **84.7 %** of the 10,000 MNIST test digits after
reduction to 16 × 16 binary. Real handwriting on the pad may score lower.

### The hardware

- **No image memory.** The chip keeps only the patch it is working on, plus the next one as it arrives.
  The PC sends the drawing 10 times, once per class (380 bytes, 66 ms at 57,600 baud). In each pass the
  chip computes the score of one class. That removes all attention-sum registers: one register holds
  the logit of the current class, and one holds the best so far.
- **Bit-serial arithmetic.** One adder multiplies by stepping through the weight bits, one bit per clock.
  While it works on channel j, a second adder builds h for channel j+1, one pixel per clock. A token takes
  145 slots of 18 clocks, which is 2,610 clocks.
- **Serial logit.** The logit and the best logit rotate through 19-bit rings, one bit per clock. A 1-bit
  adder and a 1-bit comparator update them.

About 200 flip-flops in one GF180 tile.

### UART protocol (8N1; ui[2] = 0: clock / 174, 57,600 baud at 10 MHz; ui[2] = 1: clock / 1042, 9,600 baud)

Each byte's first bit on the line (bit 0) says what kind of byte it is:

- `bit0 = 1`: **pass header**. Bits 4..1 hold the class c (0 to 9).
- `bit0 = 0`: bits 1 to 7 carry **seven pixels**.

One pass is the header followed by 37 pixel bytes, 256 pixels in all, sent token by token. Tokens go
row by row through the 4 × 4 patches, and pixels go row by row inside each patch. The last byte holds 3
padding bits. Send passes for classes 0 to 9 in order. After the last pass the chip answers with one
character, `'0'` to `'9'`.

### Pins

| Pin | Use |
|---|---|
| ui[3] / uo[4] | UART RX / TX to the RP2040 on the demo board (Tiny Tapeout "UART to USB" pinout). uo[4] is also segment E. It carries TX only while the answer is sent (about 0.2 ms). |
| uio[0..3] | PMOD UART, Tiny Tapeout pinout, top row: CTS (in), TXD (out), RXD (in), RTS (out, high = busy computing) |
| ui[0] | RX source: 0 = ui[3] (USB through the RP2040), 1 = uio[2] (PMOD) |
| ui[1] | 1 = obey CTS on uio[0] (low = go) before sending the answer |
| ui[2] | Baud rate: 0 = clock / 174 (57,600 at 10 MHz), 1 = clock / 1042 (9,600 at 10 MHz) |
| uo[0..6], uo[7] | 7-segment display; shows `-` while an image comes in. The decimal point toggles on every result. |
| uio[4..7] | The recognised digit in binary |

## How to test

**With the demo board (USB):**

1. Select the project, set the clock to 10 MHz and leave all `ui` inputs at 0. The web page does this for
   you through the bridge.
2. Open `pad/index.html` from the project repository in Chrome or Edge. Choose **Demo board USB** and
   press **Connect chip**, then pick the board's serial port. The page pastes a small MicroPython bridge
   (`pad/tt_bridge.py`) into the RP2040. The bridge forwards the image to the chip's UART on
   ui[3]/uo[4] at 57,600 baud.
3. Draw a digit. The page shows:
   - the 16 × 16 tokens it sent, shaded by the model's attention;
   - the UART bytes;
   - the chip's answer next to its own copy of the model, with all 10 class scores.

   The board's 7-segment display shows the digit.

**With a USB-UART adapter (3.3 V) on the uio PMOD:** set ui[0] = 1 (and ui[1] = 1 if the adapter uses
CTS/RTS). On the page, choose **USB-UART adapter** and 57,600 baud (ui[2] = 0) or 9,600 baud (ui[2] = 1) at a 10 MHz clock.

**From a terminal:** `python3 pad/send_digit.py PORT [--adapter] [--test N]` sends a test digit with
pyserial.

The page also works without a chip. It runs the same integer model, so you can try it straight away.

At a different clock, the baud rate is clock / 174. For example, 20 MHz gives 115,200 baud.

## External hardware

None with the Tiny Tapeout demo board: the PC talks to the chip through the board's USB port and the
RP2040. You can also use a 3.3 V USB-UART adapter on the uio PMOD (top row), optionally with RTS/CTS
flow control.
