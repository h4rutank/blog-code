"""Architecture diagram of adv_blinky: one complete, separate stack per board (SVG source for the blog image)."""
import sys
from xml.sax.saxutils import escape

W, H = 1200, 960
COMMON = ("#dbeafe", "#1d4ed8")
DIFF = ("#ffedd5", "#c2410c")
SANS = "Segoe UI, Arial, sans-serif"
MONO = "Consolas, monospace"
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>']


def text(x, y, s, size=20, font=SANS, weight="normal", fill="#111827", anchor="middle"):
    out.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')


def rect(x, y, w, h, fill, stroke, rx=8):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
               f'stroke-width="2"/>')


def box(x, y, w, h, style, lines):
    """lines: (text, size, font, weight), centred in the box."""
    rect(x, y, w, h, *style)
    total = sum(int(l[1] * 1.45) for l in lines)
    cy = y + (h - total) / 2
    for s, size, font, weight in lines:
        step = int(size * 1.45)
        text(x + w / 2, cy + step * 0.74, s, size, font, weight)
        cy += step


def title(s, size=18):
    return (s, size, SANS, "bold")


def note(s, size=14):
    return (s, size, SANS, "normal")


def code(s, size=14):
    return (s, size, MONO, "normal")


DEVICES = (
    dict(x=16, name="nRF54L15 DK", zephyr="upstream Zephyr v4.4.2",
         led_app=("nrfx TIMER", "nrf_gpio"),
         hci=("hci_driver.c", "zephyr,bt-hci-ll-sw-split"),
         ctrl=("Zephyr, open source", "CONFIG_BT_LL_SW_SPLIT=y"),
         uart=("uart_nrfx_uarte.c", "uart20"),
         led_box=[title("Nordic HAL", 17), code("nrfx_timer.c"), code("TIMER20"), code("nrf_gpio.h")],
         timer="nrf_grtc_timer.c",
         board="nrf54l15dk/nrf54l15/cpuapp", board_n="defined in upstream Zephyr",
         soc="nRF54L15", core="Arm Cortex-M33, 2.4 GHz radio"),
    dict(x=616, name="LP-EM-CC2340R53", zephyr="TI downstream Zephyr v4.4.0-ti-next",
         led_app=("k_timer", "GPIO API"),
         hci=("hci_ti.c", "ti,bt-hci"),
         ctrl=("TI, prebuilt, no source", "ble_controller.a"),
         uart=("uart_lpf3.c", "uart0"),
         led_box=[title("GPIO driver", 17), code("gpio_cc23x0.c"), code("gpio0"), code("led0 (DIO15)")],
         timer="lpf3_clockp_timer.c",
         board="lp_em_cc2340r53", board_n="not in upstream v4.4.2 (TI downstream)",
         soc="CC2340R53", core="Arm Cortex-M0+, 2.4 GHz radio"),
)
PW = 568  # width of the panel of one device
for d in DEVICES:
    px = d["x"]
    rect(px, 12, PW, 884, "#ffffff", "#9ca3af", 14)
    text(px + PW / 2, 48, d["name"], 25, weight="bold")
    text(px + PW / 2, 76, d["zephyr"], 17, fill="#374151")
    x, w = px + 16, PW - 32
    lw = 148                      # LED column
    uw = 150                      # UART column
    bw = w - uw - lw - 16         # Bluetooth column
    ux, lx = x + bw + 8, x + bw + 8 + uw + 8
    # application: the Bluetooth code is the same, the LED code differs
    rect(x, 92, w, 124, "#f9fafb", "#6b7280")
    text(x + w / 2, 118, "Application: adv_blinky (main.c)", 18, weight="bold")
    box(x + 8, 128, w - lw - 24, 80, COMMON, [title("Bluetooth LE code, messages", 17), code("bt_le_adv_start()")])
    box(x + w - lw - 8, 128, lw, 80, DIFF, [title("LED code", 17), code(d["led_app"][0]), code(d["led_app"][1])])
    # Zephyr
    rect(x, 226, w, 108, "#eff6ff", COMMON[1])
    text(x + w / 2, 254, "Zephyr", 20, weight="bold")
    third = (w - 32) / 3
    for i, label in enumerate(("Bluetooth Host", "Kernel", "Console")):
        box(x + 8 + i * (third + 8), 266, third, 58, COMMON, [title(label, 17)])
    box(x, 344, w, 52, COMMON, [title("Zephyr driver APIs", 18)])
    # drivers and controller
    box(x, 408, bw, 82, DIFF, [title("HCI driver"), code(d["hci"][0]), code(d["hci"][1], 13)])
    box(x, 498, bw, 104, DIFF, [title("Bluetooth Controller"), note(d["ctrl"][0]), code(d["ctrl"][1], 13)])
    box(ux, 408, uw, 194, DIFF, [title("UART driver", 17), code(d["uart"][0], 13), code(d["uart"][1])])
    box(lx, 408, lw, 194, DIFF, d["led_box"])
    box(x, 614, w, 66, DIFF, [title("System timer driver (used by the kernel)", 17), code(d["timer"])])
    box(x, 692, w, 102, DIFF, [title("Board definition"), note("devicetree, Kconfig", 15), code(d["board"], 15),
                               note(d["board_n"], 14)])
    box(x, 806, w, 78, DIFF, [title(d["soc"], 22), note(d["core"], 15)])

# legend
for x, style, label in ((330, COMMON, "Common"), (700, DIFF, "Different between the two boards")):
    rect(x, 916, 34, 24, style[0], style[1], 4)
    text(x + 46, 935, label, 19, anchor="start")
out.append("</svg>")
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("\n".join(out))
