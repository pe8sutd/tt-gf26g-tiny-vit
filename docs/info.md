## How it works

A tiny Vision Transformer recognises a handwritten digit (0-9) drawn on a web page on the PC.
The page sends the drawing as a 16x16 binary image over a UART; the chip shows the answer on
the 7-segment display and sends it back as an ASCII character.

(Full description below is being written.)

## How to test

Open the web page in Chrome or Edge, connect to the demo board's USB serial port at 57600 baud
(10 MHz clock), draw a digit and press Recognise.

## External hardware

None for the demo board (USB UART through the RP2040). Optional: a 3.3 V USB-UART adapter on the
uio PMOD (top row: CTS, TXD, RXD, RTS).
