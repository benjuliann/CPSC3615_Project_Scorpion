
# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## Project Context

Robotic arm (6 servos) whose control logic is written in **MIPS assembly**, run in the **MARS** simulator, with commands forwarded to an **ESP32** that drives the servos.

Pipeline:

```
controller/keyboard -> bridge/bridge.py -> (stdin) MARS running mips/scorpion.asm
  -> (stdout command lines) -> bridge.py -> (USB serial, 115200) -> ESP32 firmware -> servo PWM
```

- `reference/*.c`: C version, written first; `mips/*.asm` is hand-translated from it. Keep the two in sync.
- `mips/`: the real program. Must run in MARS (`java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm`), so only MARS-supported instructions and syscalls. `scorpion.asm` alone won't assemble; it needs the other two files.
- MARS `nc` input quirk: read_char (syscall 12) reads a whole line and returns its first char. Send one key per line (`q\n`); an empty line or closed stdin crashes MARS, so quit with `x\n`. MARS prints a blank line on exit.
- Don't pipe keys into MARS from Windows PowerShell 5.1: it prepends a UTF-8 BOM to piped input, so the first key is lost (changing `$OutputEncoding` doesn't fix it). Use Git Bash (`printf 'q\nx\n' | java ...`) or type keys interactively. Python `subprocess` (the bridge) is not affected.
- `bridge/`: Python glue. Launches MARS, feeds input, validates output lines, forwards them to the ESP32.
- `firmware/scorpion_esp32/`: Arduino/PlatformIO sketch on the ESP32.
- `UI/scorpion_ui.py`: standalone pygame UI that re-implements the joint logic in Python and skips MARS. Not part of the pipeline above.
- The "Serial protocol" section of `README.md` is the source of truth for the serial message format.
