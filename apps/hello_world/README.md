<img src="icon.svg" alt="" width="64" align="right">

# Hello World

The smallest example app: a window that says "Hello, World!". It shows what an
Micro Apps entry looks like and is handy to check that installing GTK apps works
on a machine.

## Install

    micro-apps install hello_world

It needs GTK 3, plus a C compiler, pkg-config and the GObject-introspection and
Cairo headers to build PyGObject; the manager checks them and offers the install
command. Start it from the app menu, or with `hello-world`.

## How to use

The window shows "Hello, World!" and "This is your first custom app!". Click
**Click Me!** to open a "Greetings!" dialog, and **OK** to close it.

## Good to know

- The dialog says "Welcome to SuperMicro App Manager!", an old name of this
  project.
- `tests/test_hello_world.py` is empty, so the test runner reports "no tests".

## Develop

    uv run --project apps/hello_world hello-world   # run from a checkout
    uv run run_tests.py hello_world                 # its tests, headless
