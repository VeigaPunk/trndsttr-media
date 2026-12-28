# omegaG showcase footage

Films the real [omegaG](https://github.com/VeigaPunk/omegaG) on each system it supports, then cuts the showcase videos.

| System | Filmed on | Version | Virtual pad |
| --- | --- | --- | --- |
| Linux | Arch snapshot of 2026-05-24 with Hyprland, software rendering | 3.3.0 release tarball | DualSense on `/dev/uhid`, bound by the kernel's `hid-playstation` |
| Windows | Windows Server 2025 with tmux in WSL | 3.1.0 installer, the one omegaG's site gives Windows users | DualShock 4 on the ViGEm bus |

1. Run the `omegag-footage-linux` and `omegag-footage-windows` workflows by hand. Each uploads the recording and `events.jsonl`, the time of every press.
2. Unpack each artifact into its own folder.
3. Draw the pad and cut the videos:

```sh
python footage/omegag/pad_art.py out/art
python footage/omegag/edit.py footage/omegag/plan-linux.json out/take-linux out/art out/videos
python footage/omegag/edit.py footage/omegag/plan-windows.json out/take-windows out/art out/videos
```

`linux/show.txt` and `windows/show.txt` hold the button presses. The plans hold captions and cuts, and `offset`: the second of the recording at which the first press happens. Measure it again for every new take. `--still SECONDS` writes a frame instead of a video.

Notes for a new take:

- omegaG 3.3.0 switches workspaces with `hyprctl dispatch workspace N`. Hyprland 0.55.2 and 0.57.2 refuse that when they run on a Lua config. 0.57 ships only a Lua example and may have dropped the older format (not tested). The take therefore uses a `hyprland.conf` on 0.55.2.
- The Linux `options` macro waits longer than the shipped one, because windows open slowly without a graphics card.
- Keep author addresses, news pages and the runner's own windows out of the picture.
