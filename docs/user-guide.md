# The Scorpion: User Guide

## Parts list
TODO

## Wiring
TODO

## Software setup (MARS, Python, ESP32)
See [setup.md](setup.md).

## Running the program
TODO

## Control chart

Controller is the main input; keyboard is the backup.

| Controller | Key | Joint | Direction |
|------------|-----|-------|-----------|
| Left stick left / right | `q` / `a` | base | + / − |
| Left stick down / up | `w` / `s` | shoulder | + / − |
| Right stick up / down | `e` / `d` | elbow | + / − |
| LT / LB | `r` / `f` | wrist pitch | + / − |
| RT / RB | `t` / `g` | wrist roll | + / − |
| B / A | `y` / `h` | gripper | close / open (hold to repeat) |
| Y | `z` | all | reset to start position (keeps running) |
| X | `x` / `Esc` | — | quit |

Holding a keyboard joint key overrides the controller.

## Troubleshooting
TODO
