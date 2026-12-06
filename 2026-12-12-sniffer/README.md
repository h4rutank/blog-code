# スニファ入門 - WiresharkでBLEのパケット取得

| ファイル | 内容 |
|-|-|
| `sniffer_adv/` | スニファで観察するアプリ（nRF54L15-DK）。接続できるアドバタイズを100 ms間隔で出し、Battery Serviceを持つ |

確認した環境は、Zephyr（Upstream）`v4.4.2`、Zephyr SDK 1.0.1、ボード`nrf54l15dk/nrf54l15/cpuapp`である。

## 新規プロジェクトへの追加方法

Zephyrの新規アプリを`hello_world`サンプルから作り、中身をこのリポジトリのファイルで置き換える。ワークスペースの作り方は、[Zephyr入門 (1)](https://h4rutank.github.io/electronics/2026/10/31/zephyr-1.html)を参照する。`west.yml`の`name-allowlist`には、`hal_nordic`が必要である。

### 1. 新規アプリを作る
VS CodeのWorkbench for Zephyrで**Add Application**を選び、次の内容で作る。

| 項目 | 内容 |
|-|-|
| west workspace | `C:\zephyr-ws`（記事の例） |
| Toolchain | Zephyr SDK 1.0.1 |
| Board | `nrf54l15dk/nrf54l15/cpuapp` |
| Sample project | `hello_world` |
| アプリ名 | `sniffer_adv` |

### 2. ファイルを上書きする
次は、PowerShellでの例である。

```powershell
git clone https://github.com/h4rutank/blog-code.git C:\blog-code
```

```powershell
Copy-Item -Recurse -Force C:\blog-code\2026-12-12-sniffer\sniffer_adv\* C:\zephyr-ws\applications\sniffer_adv
```

上書きされるのは、`CMakeLists.txt`、`prj.conf`、`src/main.c`である。

### 3. ビルドして書き込む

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
west build -p always -b nrf54l15dk/nrf54l15/cpuapp applications\sniffer_adv -d applications\sniffer_adv\build
```

```powershell
west flash -d applications\sniffer_adv\build
```
