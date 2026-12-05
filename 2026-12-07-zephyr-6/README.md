# Zephyr入門 (6) - nRF54L15からCC2340R53への移植

| ファイル | 内容 |
|-|-|
| `adv_blinky/` | 移植元のアプリ（nRF54L15 DK）。接続できない広告を出しながら、`nrfx`のタイマでLEDを点滅する |
| `adv_blinky_cc2340r53/` | CC2340R53へ移植したアプリ（LP-EM-CC2340R53、ボード`lp_em_cc2340r53/cc2340r53`、TI版Zephyr `v4.4.0-ti-next`のコミット`f88f05f00778`）。LEDの点滅は、`k_timer`とZephyrのGPIO APIに置き換えた |

## 新規プロジェクトへの追加方法

Zephyrの新規アプリを`hello_world`サンプルから作り、中身をこのリポジトリのファイルで置き換える。

| | 移植元 | 移植後 |
|-|-|-|
| リポジトリのフォルダ | `adv_blinky/` | `adv_blinky_cc2340r53/` |
| ワークスペース（記事の例） | `C:\zephyr-ws` | `C:\zephyr-ti-ws` |
| Zephyr | Upstream `v4.4.2` | TI版 `v4.4.0-ti-next`（`f88f05f00778`） |
| `west.yml`の`name-allowlist`に必要なHAL | `hal_nordic` | `hal_ti` |
| ボード | `nrf54l15dk/nrf54l15/cpuapp` | `lp_em_cc2340r53/cc2340r53` |

ワークスペースの作り方は、[Zephyr入門 (1)](https://h4rutank.github.io/electronics/2026/10/31/zephyr-1.html)（Upstream）と[Zephyr入門 (5)](https://h4rutank.github.io/electronics/2026/11/09/zephyr-5.html)（TI版）を参照する。Zephyr SDKは1.0.1を使う。

### 1. 新規アプリを作る
VS CodeのWorkbench for Zephyrで**Add Application**を選び、次の内容で作る。

| 項目 | 内容 |
|-|-|
| west workspace | 上の表のワークスペース |
| Toolchain | Zephyr SDK 1.0.1 |
| Board | 上の表のボード |
| Sample project | `hello_world` |
| アプリ名 | `adv_blinky` |

### 2. ファイルを上書きする
このリポジトリを取得して、対象のフォルダの中身を、作成したアプリのフォルダへ上書きコピーする。次は、PowerShellでの例である。

```powershell
git clone https://github.com/h4rutank/blog-code.git C:\blog-code
```

移植元（nRF54L15 DK）の場合:

```powershell
Copy-Item -Recurse -Force C:\blog-code\2026-12-07-zephyr-6\adv_blinky\* C:\zephyr-ws\applications\adv_blinky
```

移植後（CC2340R53）の場合:

```powershell
Copy-Item -Recurse -Force C:\blog-code\2026-12-07-zephyr-6\adv_blinky_cc2340r53\* C:\zephyr-ti-ws\applications\adv_blinky
```

上書きされるのは、次のファイルである。

| ファイル | 移植元 | 移植後 |
|-|-|-|
| `CMakeLists.txt` | あり | あり |
| `prj.conf` | あり | あり |
| `src/main.c` | あり | あり |
| `boards/lp_em_cc2340r53_cc2340r53.overlay` | なし | あり |

### 3. ビルドして書き込む
Workbenchでアプリをビルドする。コマンドでビルドする場合は、ワークスペースのPython仮想環境を有効にして、次を実行する。

移植元（nRF54L15 DK）:

```powershell
cd C:\zephyr-ws
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
$env:ZEPHYR_SDK_INSTALL_DIR = "$env:USERPROFILE\zephyr-sdk-1.0.1"
```

```powershell
west build -p always -b nrf54l15dk/nrf54l15/cpuapp applications\adv_blinky -d applications\adv_blinky\build
```

```powershell
west flash -d applications\adv_blinky\build
```

移植後（CC2340R53）:

```powershell
cd C:\zephyr-ti-ws
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
$env:ZEPHYR_SDK_INSTALL_DIR = "$env:USERPROFILE\zephyr-sdk-1.0.1"
```

```powershell
west build -p always -b lp_em_cc2340r53/cc2340r53 applications\adv_blinky -d applications\adv_blinky\build
```

CC2340R53は、`applications\adv_blinky\build\zephyr\zephyr.hex`をUniFlashで書き込む。

ビルドの出力先は、使い方によって`build\primary\zephyr`になることがある。
