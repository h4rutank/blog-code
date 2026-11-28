# Zephyr入門 (6) - nRF54L15からCC2340R53への移植

| ファイル | 内容 |
|-|-|
| `adv_blinky/` | 移植元のアプリ（nRF54L15 DK）。接続できない広告を出しながら、`nrfx`のタイマでLEDを点滅する |
| `adv_blinky_cc2340r53/` | CC2340R53へ移植したアプリ（LP-EM-CC2340R53、ボード`lp_em_cc2340r53/cc2340r53`、TI版Zephyr `v4.4.0-ti-next`のコミット`f88f05f00778`）。LEDの点滅は、`k_timer`とZephyrのGPIO APIに置き換えた |
| `check_adv_blinky.py` | `adv_blinky`の広告を、nRF Snifferで取り込んで判定する |
| `diagram/make_arch_svg.py` | 記事のアーキテクチャ図（SVG）を生成する |

## check_adv_blinky.py

### 必要なもの
- Windows（取り込みの停止に`taskkill`を使う）
- Python 3（追加のパッケージは不要）
- `nrfutil`の`ble-sniffer`コマンド（確認した版は0.21.0）と、nRF Sniffer for Bluetooth LEを書き込んだボード
- Wiresharkに含まれる`tshark`（確認した版は4.6.8）。PATHにない場合は、`C:\Program Files\Wireshark\tshark.exe`を使う

### 使い方
`<アドレス>`は、確認するボードの広告アドレスである。

```powershell
python -I check_adv_blinky.py --addr <アドレス> --port <スニファのCOMポート> --seconds 20 --keep adv.pcap
```

保存した取り込みを判定し直す場合は、次のとおりである。

```powershell
python -I check_adv_blinky.py --addr <アドレス> --pcap adv.pcap
```

取り込みを終えるときに、同じPCで動いている他の`nrfutil-ble-sniffer.exe`も停止する。

### 判定する内容

| 判定 | 内容 |
|-|-|
| 1 | 指定したアドレスのパケットが取れた |
| 2 | PDUの種類が、すべて`ADV_NONCONN_IND` |
| 3 | チャンネル37、38、39のすべてで見えた |
| 4 | 同じチャンネルでの間隔の中央値が、およそ100〜160 ms（スクリプトの範囲は99〜161 ms） |
| 5 | 広告データ（Flags、名前`Adv Blinky`）が期待どおりのパケットが、98%以上 |

判定の前に、次のパケットを除く。

- 時刻が1秒を超えて飛んだ最後の位置より前のパケット（取り込みを始める前の受信データ）
- CRCエラーのパケット

LEDの点滅は電波では分からないので、ボードとシリアルのログで確認する。

## diagram/make_arch_svg.py

SVGを出力する。PNGへの変換には、Inkscapeを使った。

```powershell
python -I diagram/make_arch_svg.py architecture.svg
```

```powershell
& "C:\Program Files\Inkscape\bin\inkscape.com" architecture.svg --export-type=png --export-filename=architecture.png --export-width=1600
```
