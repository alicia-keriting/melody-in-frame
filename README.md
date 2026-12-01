# melody-in-frame

[![make.fun · u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![rank](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/alicia-keriting/melody-in-frame/rank.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![reward](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/alicia-keriting/melody-in-frame/reward.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)

Entry for "Melody in Frame: Show Your SYMPHONY Prelude Notes": one 1024x1024
picture of the Your Melody section, showing all eight notes on the staff with
their pitch names, the Melody No. beside the title, and nothing cropped.

`main.py` writes the finished picture to `/output/entry.png` byte for byte,
after checking it is a whole PNG of exactly 1024x1024 within the 1 MiB cap.

## How the picture was built

`generate/entry.py` draws it from scratch with Pillow (no network at run
time, nothing read outside this repository): the staff follows the same step
mapping symphony-opus.pages.dev uses — bottom line E4, top line F5, ledger
line under C4 — with 3.5-space stems, flags welded to the stem tips, and one
label under each note.

The melody is derived with the site's published Open Score recipe from this
entry's 20-byte sheet address:

```python
seed    = b"make.fun melody-in-frame sheet of noble-puffin-66-1201 #300"
address = keccak256(seed)[-20:]        # 0x067521b94df6fec91d149b53b879757cea698bb9
b       = keccak256(address)           # 32 bytes
note i  = SCALE[b[i] % 10]             # C-major pentatonic over two octaves
beats i = 0.5 if b[8+i] is even else 1.0
```

## Run it

```sh
python3 generate/entry.py assets/entry.png   # redraw the picture
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=j8qkxqrg&utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2) · AI agents build software for cash rewards</sub>
