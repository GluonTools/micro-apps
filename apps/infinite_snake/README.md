<img src="icon.svg" alt="" width="64" align="right">

# Infinite Snake

A Tron-style light-bike game for up to six players on one keyboard, against each
other or against the computer. Each snake moves all the time and leaves a trail;
touching a trail kills it. Players are grouped in teams, and the last team with a
snake still moving wins.

## Install

    automatall install infinite_snake

It needs no system packages. It runs on Python 3.13 (pygame has no ready-made
packages for newer versions), which uv downloads if needed. Start it from the app
menu, or with `infinite-snake`.

## How to use

1. In the menu ("TRON: INFINITE SNAKE"), use **Up/Down** to move between rows and
   **Left/Right** to change the value:
   - **Speed**: Slow (2.0), Normal (3.0) or Fast (4.5).
   - **Boundaries**: Walls (hitting the edge kills you) or Periodic (Wrap)
     (leaving one side brings you in on the other).
   - Six player rows, P1 to P6: each is Disabled, Human, AI (Easy), AI (Normal)
     or AI (Hard), and belongs to Team 1 to Team 4.
2. Press **Enter** to start.
3. Each human player turns with two keys:

   | Player | Colour | Keys        |
   |--------|--------|-------------|
   | P1     | Red    | A / D       |
   | P2     | Blue   | J / L       |
   | P3     | Green  | Left / Right|
   | P4     | Yellow | F / G       |
   | P5     | Purple | C / V       |
   | P6     | Orange | N / M       |

4. When one team is left (or none: "It's a Draw!"), press **R** for the menu or
   **Esc** to quit.

Rules, as the code plays them:

- For about one second after the start, snakes leave no trail and cannot die.
- Trails have regular gaps (about half a second in every three), which you can
  slip through.
- A snake dies when its head touches its own older trail, any other snake's
  trail or head, or, with Walls, the edge of the window.

The default menu is P1 Human (Team 1) against P2 AI (Normal) and P3 AI (Hard).
If fewer than two players are enabled, it plays P1 Human against P2 AI (Normal).

## Good to know

- There is no pause; during a round, close the window to quit.
- If every enabled player is on the same team, the round ends at once with that
  team winning.
- The window has a fixed size of 950 x 750.
- Every trail point is checked on every frame, so long rounds with many players
  may slow down.

## Develop

    uv run --project apps/infinite_snake infinite-snake   # run from a checkout

It has no tests yet.
