# anti-slop

A Claude Code skill that keeps AI tells out of your code, UI and writing. It also ships a checker script you can run on any file or git diff.

It catches things like:

- "delve", "seamless", "robust", "Great question!"
- em dashes everywhere
- comments that restate the code (`// loop through each item`)
- step narration and banner comments
- purple gradient heroes, "Acme Corp", "Unlock the power of AI"
- emoji bullets and "successfully!" in UI strings
- `UserServiceFactoryImpl`-style abstraction nobody asked for

## What it looks like

```
$ anti-slop src/
src/Hero.tsx:1: note: comment restates code: 'loop through'
src/Hero.tsx:3: warn: step narration comment: 'Step 1:'
src/Hero.tsx:4: warn: filler word: 'Unlock the'
src/Hero.tsx:4: warn: stock hero copy: 'Unlock the power'
4 hits (3 warn, 1 note)
```

Exit code is 1 when there are warnings, so it fails a CI job or a commit.

## Install

As a command line tool:

```sh
pip install git+https://github.com/arjedc/anti-slop
anti-slop README.md src/
```

As a Claude Code skill, so Claude avoids the tells while it writes:

```sh
git clone https://github.com/arjedc/anti-slop ~/.claude/skills/anti-slop
```

No API key, no config, no dependencies. Pure Python 3.9+.

## Use it

```sh
anti-slop README.md src/Hero.tsx     # files
anti-slop src/                       # whole folder (skips node_modules, .git, build output)
git diff | anti-slop -               # only the lines you added
```

Flags:

- `--min warn` hides the softer notes
- `--json` for tooling
- put `slop-ignore` on a line to skip it

Test, seed and fixture files get a pass on placeholder names like Acme.

### pre-commit

```yaml
repos:
  - repo: https://github.com/arjedc/anti-slop
    rev: v0.2.0
    hooks:
      - id: anti-slop
```

### GitHub Actions

```yaml
- uses: actions/checkout@v4
- run: pip install git+https://github.com/arjedc/anti-slop
- run: git diff origin/main...HEAD | anti-slop --min warn -
```

## Tests

```sh
python -m unittest test_slop_check
```

28 tests. The rules were tuned against about 600 real files to cut false alarms.

## License

MIT
