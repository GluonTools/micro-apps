<img src="icon.svg" alt="" width="64" align="right">

# Calculator

A basic four-function calculator in a small window. It is an example app.

## Install

    micro-apps install calculator

It needs GTK 3, plus a C compiler, pkg-config and the GObject-introspection and
Cairo headers to build PyGObject; the manager checks them and offers the install
command. Start it from the app menu, or with `calculator`.

## How to use

Click the buttons; there is no keyboard input.

- **0**–**9** and **.** type a number.
- **+**, **-**, **×**, **÷** choose the operation; type the second number, then
  press **=**.
- **C** clears everything.
- **±** changes the sign of the number being typed.
- **%** divides the number shown by 100.

## Good to know

- It works on two numbers at a time. In `2 + 3 + 4 =`, the second **+** drops
  the `2`, and the result is `7.0`.
- Results are shown as decimals (`2 + 3 =` shows `5.0`). Typing a digit right
  after **=** adds it to the end of the result (`5.03`) instead of starting a
  new number; press **C** first.
- Dividing by zero gives `0`.

## Develop

    uv run --project apps/calculator calculator   # run from a checkout

It has no tests yet.
