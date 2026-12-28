-- Omarchy's bindings that omegaG's default map sends, on a plain Hyprland.
hl.monitor({ output = "", mode = "1920x1080@60", position = "auto", scale = 1 })
hl.config({
    general = { gaps_in = 6, gaps_out = 14, border_size = 2,
        col = { active_border = { colors = { "rgba(4d7cffee)", "rgba(ff5cbaee)" }, angle = 45 }, inactive_border = "rgba(2b2c33ff)" } },
    decoration = { rounding = 8, shadow = { enabled = false }, blur = { enabled = false } },
    animations = { enabled = true },
    misc = { force_default_wallpaper = 0, disable_hyprland_logo = true, disable_splash_rendering = true },
    ecosystem = { no_update_news = true, no_donation_nag = true },
    input = { kb_layout = "us", follow_mouse = 1 },
    cursor = { no_hardware_cursors = true },
})
hl.curve("out", { type = "bezier", points = { { 0.23, 1 }, { 0.32, 1 } } })
hl.animation({ leaf = "workspaces", enabled = true, speed = 3, bezier = "out", style = "slide" })
hl.animation({ leaf = "windows", enabled = true, speed = 3, bezier = "out", style = "popin 85%" })
hl.bind("SUPER + SPACE", hl.dsp.exec_cmd("fuzzel"))
hl.bind("SUPER + ALT + SPACE", hl.dsp.exec_cmd("bash ~/menu.sh"))
hl.bind("SUPER + ALT + RETURN", hl.dsp.exec_cmd("foot -e tmux new-session -A -s omp"))
