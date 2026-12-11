![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg)

# Tiny ViT: a Vision Transformer digit recogniser for Tiny Tapeout GF 26g

Draw a digit on a web page. The PC sends it over UART to a tiny **Vision Transformer** on a GF180 Tiny
Tapeout chip, and the answer lights the 7-segment display and comes back to the page.

- [Project documentation (datasheet page)](docs/info.md)
- **Web page:** [pad/index.html](pad/index.html). Open it in Chrome or Edge. It talks to the chip with Web
  Serial, and without a chip it runs the same integer model itself.

| Folder | Contents |
|---|---|
| `src/` | Verilog: `project.v` (top, pins, protocol), `vit_core.v` (the transformer), `vit_rom.v` (weights, generated), `uart_rx_tx.v`, `seg7.v` |
| `test/` | cocotb testbench. It sends MNIST digits over the UART and checks the answer on the UART, the display and the uio pins, and also tests the PMOD UART with CTS/RTS. |
| `model/` | `golden.py` (bit-exact reference model), `gen_rom.py` (weights to Verilog), `gen_pad.py` (weights to the web page), `weights.json` |
| `pad/` | `index.html` (drawing pad, 7-segment view, UART log, scores), `tt_bridge.py` (MicroPython USB-to-UART bridge for the demo board's RP2040), `send_digit.py` (command line) |

## Network

| Item | Value |
|---|---|
| Input | 16 × 16 binary image, 16 tokens of 4 × 4 pixels |
| Patch + position embedding | 16 channels, ReLU; 2-D position embedding (row + column) |
| Attention | one layer, CLS-token query, base-2 softmax with 5 levels, 8 value channels |
| Classifier | linear, 10 classes |
| Weights | 3,275 bits (4 to 7 bit integers) |
| Accuracy | 84.7 % on the 10,000 MNIST test digits (16 × 16 binary) |

The Verilog was checked against `model/golden.py` on 1,302 images: 1,000 MNIST test digits plus random
and all-black and all-white patterns. Every answer matched.

## Interface

| Path | Pins | Speed |
|---|---|---|
| UART to USB (demo board RP2040) | ui[3] = RX, uo[4] = TX | ui[2] = 0: clock / 174 (57,600 baud at 10 MHz); ui[2] = 1: clock / 1042 (9,600 baud) |
| UART PMOD with optional flow control | uio[0] CTS, uio[1] TXD, uio[2] RXD, uio[3] RTS; ui[0] = 1 selects it, ui[1] = 1 obeys CTS | same |
| 7-segment | uo[7:0] | the digit, `-` while busy |
| Digit | uio[7:4] | binary |

## What is Tiny Tapeout?

Tiny Tapeout is an educational project that aims to make it easier and cheaper than ever to get your
digital and analog designs manufactured on a real chip. See https://tinytapeout.com.
