<div align="center">
<h1 align="center">MoneyPrinterTurbo 💸</h1>

<p align="center">
  <a href="https://github.com/harry0703/MoneyPrinterTurbo/stargazers"><img src="https://img.shields.io/github/stars/harry0703/MoneyPrinterTurbo.svg?style=for-the-badge" alt="Stargazers"></a>
  <a href="https://github.com/harry0703/MoneyPrinterTurbo/issues"><img src="https://img.shields.io/github/issues/harry0703/MoneyPrinterTurbo.svg?style=for-the-badge" alt="Issues"></a>
  <a href="https://github.com/harry0703/MoneyPrinterTurbo/network/members"><img src="https://img.shields.io/github/forks/harry0703/MoneyPrinterTurbo.svg?style=for-the-badge" alt="Forks"></a>
  <a href="https://github.com/harry0703/MoneyPrinterTurbo/blob/main/LICENSE"><img src="https://img.shields.io/github/license/harry0703/MoneyPrinterTurbo.svg?style=for-the-badge" alt="License"></a>
</p>

<h3>Tiếng Việt | <a href="README-en.md">English</a> | <a href="README.md">简体中文</a> | <a href="README-ar.md">العربية</a></h3>

<div align="center">
  <a href="https://trendshift.io/repositories/8731" target="_blank"><img src="https://trendshift.io/api/badge/repositories/8731" alt="harry0703%2FMoneyPrinterTurbo | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</div>

Chỉ cần cung cấp một <b>chủ đề</b> hoặc <b>từ khóa</b> cho video, hệ thống sẽ tự động tạo nội dung lời thoại, tư liệu video,
phụ đề và nhạc nền, sau đó tổng hợp thành một video ngắn độ phân giải cao.

<p align="center">
  <sub>
    Cảm ơn <a href="https://aihubmix.com/?aff=CEve">AIHubMix</a> đã tài trợ cho dự án. AIHubMix hỗ trợ sâu OpenAI, Claude, Gemini, DeepSeek, Zhipu, Qwen và nhiều mô hình hàng đầu khác, cung cấp điểm truy cập một cửa tới GPT-5.5, deepseek-v4-flash và hơn 700 mô hình, bao gồm cả lựa chọn miễn phí với độ ổn định phù hợp cho môi trường sản xuất.
  </sub>
</p>

### WebUI

![](docs/webui-en.jpg)

### Giao diện API

![](docs/api.jpg)

</div>

## Tính năng 🎯

- [x] Kiến trúc **MVC** đầy đủ, mã nguồn có cấu trúc rõ ràng, dễ bảo trì, hỗ trợ cả `API` và `giao diện Web`
- [x] Hỗ trợ **AI tạo kịch bản video**, đồng thời cho phép dùng **kịch bản tùy chỉnh**
- [x] Hỗ trợ nhiều tỷ lệ video **độ phân giải cao**
  - [x] Dọc 9:16, `1080x1920`
  - [x] Ngang 16:9, `1920x1080`
- [x] Hỗ trợ **tạo video hàng loạt**, có thể tạo nhiều phiên bản cùng lúc rồi chọn bản ưng ý nhất
- [x] Hỗ trợ đặt **thời lượng từng clip**, giúp điều chỉnh tần suất chuyển tư liệu
- [x] Hỗ trợ kịch bản video bằng cả **tiếng Trung** và **tiếng Anh**
- [x] Hỗ trợ **nhiều giọng đọc** tổng hợp, có thể **nghe thử theo thời gian thực**
- [x] Hỗ trợ **tạo phụ đề**, có thể chỉnh `font`, `vị trí`, `màu`, `cỡ chữ` và hỗ trợ `viền phụ đề`
- [x] Hỗ trợ **nhạc nền**, có thể chọn ngẫu nhiên hoặc chỉ định file nhạc, đồng thời chỉnh được `âm lượng nhạc nền`
- [x] Nguồn tư liệu video là **HD** và **miễn phí bản quyền**, đồng thời có thể dùng **tư liệu local** của bạn
- [x] Hỗ trợ tích hợp nhiều mô hình như **OpenAI**, **AIHubMix**, **Moonshot**, **Azure**, **gpt4free**, **one-api**, **Qwen**, **Google Gemini**, **Ollama**, **DeepSeek**, **MiniMax**, **ERNIE**, **Pollinations**, **ModelScope** và nhiều provider khác

## Video demo 📺

### Dọc 9:16

<table>
<thead>
<tr>
<th align="center"><g-emoji class="g-emoji" alias="arrow_forward">▶️</g-emoji> How to Add Fun to Your Life </th>
<th align="center"><g-emoji class="g-emoji" alias="arrow_forward">▶️</g-emoji> What is the Meaning of Life</th>
</tr>
</thead>
<tbody>
<tr>
<td align="center"><video src="https://github.com/harry0703/MoneyPrinterTurbo/assets/4928832/a84d33d5-27a2-4aba-8fd0-9fb2bd91c6a6"></video></td>
<td align="center"><video src="https://github.com/harry0703/MoneyPrinterTurbo/assets/4928832/112c9564-d52b-4472-99ad-970b75f66476"></video></td>
</tr>
</tbody>
</table>

### Ngang 16:9

<table>
<thead>
<tr>
<th align="center"><g-emoji class="g-emoji" alias="arrow_forward">▶️</g-emoji> What is the Meaning of Life</th>
<th align="center"><g-emoji class="g-emoji" alias="arrow_forward">▶️</g-emoji> Why Exercise</th>
</tr>
</thead>
<tbody>
<tr>
<td align="center"><video src="https://github.com/harry0703/MoneyPrinterTurbo/assets/4928832/346ebb15-c55f-47a9-a653-114f08bb8073"></video></td>
<td align="center"><video src="https://github.com/harry0703/MoneyPrinterTurbo/assets/4928832/271f2fae-8283-44a0-8aa0-0ed8f9a6fa87"></video></td>
</tr>
</tbody>
</table>

## Yêu cầu hệ thống 📦

- Nền tảng khuyến nghị: Windows 10+, macOS 11+ hoặc một bản phân phối Linux phổ biến
- Không bắt buộc có GPU, nhưng nên có nếu bạn muốn tăng tốc nhận diện phụ đề local, xử lý video hoặc tạo video hàng loạt mượt hơn

| Hạng mục | Tối thiểu    | Khuyến nghị | Tốt nhất  |
| -------- | ------------ | ----------- | --------- |
| CPU      | 4 nhân       | 6 đến 8 nhân | 8+ nhân   |
| RAM      | 4 GB         | 8 GB        | 16+ GB    |
| GPU      | Không bắt buộc | 4+ GB VRAM | 8+ GB VRAM |

- Nếu bạn chủ yếu dùng LLM cloud, TTS cloud và nguồn tư liệu online, CPU và RAM quan trọng hơn GPU
- Nếu dùng `faster-whisper`, tạo video hàng loạt hoặc xử lý local nặng hơn, GPU sẽ cải thiện tốc độ đáng kể

## Bắt đầu nhanh 🚀

### Hướng khuyến nghị

- Người dùng Windows: dùng gói một cú nhấp trước để thử local nhanh nhất
- Người dùng macOS / Linux: dùng `uv sync --frozen` làm cách cài đặt local chính
- Nếu muốn runtime tách biệt hơn: dùng Docker

### Chạy trên Google Colab

Muốn thử MoneyPrinterTurbo mà không cần cài môi trường local? Có thể chạy trực tiếp trên Google Colab.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/harry0703/MoneyPrinterTurbo/blob/main/docs/MoneyPrinterTurbo.ipynb)

### Windows

Gói tải về hiện vẫn là bản build đóng gói cũ `v1.2.6`. Sau khi tải, hãy chạy `update.bat` trước để cập nhật lên mã nguồn mới nhất.

Google Drive (v1.2.6): https://drive.google.com/file/d/1HsbzfT7XunkrCrHw5ncUjFX8XX4zAuUh/view?usp=sharing

Sau khi tải xuống, nên **nhấp đúp** `update.bat` để cập nhật lên **mã mới nhất**, rồi **nhấp đúp** `start.bat` để khởi động.

Sau khi chạy, trình duyệt sẽ tự mở. Nếu trang trắng, nên dùng **Chrome** hoặc **Edge**.

### Hệ điều hành khác

Hiện chưa có gói khởi động một cú nhấp cho các hệ khác. Xem phần **Cài đặt & triển khai** bên dưới. Nên dùng **docker** để triển khai vì thuận tiện hơn.

## Cài đặt & triển khai 📥

### Điều kiện chuẩn bị

#### ① Clone dự án

```shell
git clone https://github.com/harry0703/MoneyPrinterTurbo.git
```

#### ② Sửa file cấu hình

- Sao chép file `config.example.toml` và đổi tên thành `config.toml`
- Làm theo hướng dẫn trong `config.toml` để cấu hình `pexels_api_keys` và `llm_provider`; tùy provider LLM được chọn, hãy điền API key tương ứng
- Nếu muốn dùng provider đa mô hình được khuyến nghị, có thể đặt `llm_provider` thành `aihubmix` và nhập API key tương ứng

### Triển khai bằng Docker 🐳

#### ① Khởi động Docker container

Nếu chưa cài Docker, hãy cài trước tại https://www.docker.com/products/docker-desktop/
Nếu dùng Windows, hãy tham khảo tài liệu của Microsoft:

1. https://learn.microsoft.com/en-us/windows/wsl/install
2. https://learn.microsoft.com/en-us/windows/wsl/tutorials/wsl-containers

```shell
cd MoneyPrinterTurbo
docker-compose up
```

> Lưu ý: Docker phiên bản mới thường tự cài Docker Compose dưới dạng plugin, khi đó lệnh khởi động có thể đổi thành `docker compose up`

#### ② Truy cập giao diện Web

Mở trình duyệt và truy cập http://127.0.0.1:8501

#### ③ Truy cập giao diện API

Mở trình duyệt và truy cập http://127.0.0.1:8080/docs hoặc http://127.0.0.1:8080/redoc

### Cài đặt thủ công 📦

#### ① Tạo môi trường ảo Python

Khuyến nghị dùng [uv](https://docs.astral.sh/uv/) để quản lý môi trường Python và dependency, với Python `3.11` là runtime mặc định.

```shell
git clone https://github.com/harry0703/MoneyPrinterTurbo.git
cd MoneyPrinterTurbo
uv python install 3.11
uv sync --frozen
```

Nếu chưa dùng `uv`, bạn vẫn có thể dùng `venv + pip`.

```shell
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ghi chú:

- `pyproject.toml` hiện là manifest dependency chính.
- `uv.lock` cố định môi trường đã resolve, nên mặc định khuyến nghị dùng `uv sync --frozen`.
- `requirements.txt` chỉ được giữ lại cho cách cài legacy bằng `pip`.

#### ② Khởi chạy giao diện Web 🌐

Lưu ý cần chạy các lệnh dưới đây trong `thư mục gốc` của dự án MoneyPrinterTurbo.

###### Windows

```powershell
.\webui.bat
```

Cũng có thể chạy `webui.bat` trong CMD.
`webui.bat` ưu tiên dùng `.venv` của dự án hoặc Python đóng gói kèm bản portable. Nếu không tìm thấy Python của dự án nhưng có `uv`, script sẽ tự fallback sang `uv run streamlit`.
Để các thiết bị khác trong LAN truy cập WebUI, chạy `set MPT_WEBUI_HOST=0.0.0.0` trước khi chạy `webui.bat`.

###### macOS hoặc Linux

```shell
uv run streamlit run ./webui/Main.py --browser.gatherUsageStats=False
```

Nếu đã kích hoạt môi trường ảo thủ công, bạn vẫn có thể chạy:

```shell
sh webui.sh
```

Sau khi khởi chạy, trình duyệt sẽ tự mở.

#### ③ Khởi chạy dịch vụ API 🚀

```shell
uv run python main.py
```

Nếu đã kích hoạt môi trường ảo thủ công, bạn vẫn có thể chạy:

```shell
python main.py
```

## Cảm ơn đặc biệt 🙏

Vì việc **triển khai** và **sử dụng** dự án này vẫn có ngưỡng nhất định với một số người mới, chúng tôi xin gửi lời cảm ơn đặc biệt tới:

**RecCloud (nền tảng dịch vụ đa phương tiện dùng AI)** vì đã cung cấp miễn phí dịch vụ `AI Video Generator` dựa trên dự án này.
Dịch vụ cho phép sử dụng online mà không cần tự triển khai, rất tiện lợi.

- Bản tiếng Trung: https://reccloud.cn
- Bản tiếng Anh: https://reccloud.com

![](docs/reccloud.com.jpg)

## Cảm ơn nhà tài trợ 🙏

Cảm ơn Picwish https://picwish.com đã hỗ trợ và tài trợ dự án, giúp dự án tiếp tục được cập nhật và bảo trì.

Picwish tập trung vào **xử lý hình ảnh**, cung cấp nhiều **công cụ xử lý ảnh** giúp đơn giản hóa các thao tác phức tạp, khiến việc xử lý ảnh trở nên dễ dàng hơn.

![picwish.jpg](docs/picwish.com.jpg)

## Tổng hợp giọng nói 🗣

Danh sách tất cả giọng nói được hỗ trợ có thể xem tại đây: [Voice List](./docs/voice-list.txt)

Provider TTS mặc định là **Edge TTS** (miễn phí, không cần API key). Trong WebUI, nó hiển thị là **"Azure TTS V1"**; đây là cùng một cơ chế. Để đổi giọng, đặt `voice_name` trong `config.toml` hoặc chọn trong dropdown giọng nói của WebUI.

> **Lưu ý:** "Azure TTS V1" (Edge TTS, miễn phí) và "Azure TTS V2" (Azure Speech SDK trả phí) là hai lựa chọn khác nhau trong WebUI. Chỉ V2 cần Azure API key.

Để dùng giọng **Azure TTS V2** chất lượng cao hơn, hãy cấu hình thông tin Azure Speech trong `config.toml`:

```toml
[azure]
speech_key = "your-azure-speech-key"
speech_region = "eastus"
```

Giọng Azure TTS V2 cần subscription [Azure Speech Services](https://portal.azure.com/). 9 giọng Azure được thêm ở v1.1.2 thường tự nhiên hơn Edge TTS trong phần lớn tình huống.

## Tạo phụ đề 📜

Hiện có 2 cách tạo phụ đề:

- **edge**: Dùng timestamp từ Edge TTS để căn phụ đề. Nhanh, không cần GPU, chạy được trên mọi máy. Độ chính xác phụ thuộc vào tín hiệu timing của TTS, đôi khi có thể lệch với câu phức tạp.
- **whisper**: Chạy `faster-whisper` local để nhận diện audio đã tạo và sinh timestamp theo từng từ. Chậm hơn (vài giây đến khoảng 1 phút mỗi clip trên CPU tùy model), cần tải model (~250 MB với `large-v3-turbo`, ~3 GB với `large-v3`), nhưng phụ đề chính xác hơn và không phụ thuộc provider TTS.

Bạn có thể chuyển đổi bằng cách sửa `subtitle_provider` trong file cấu hình `config.toml`.

Khuyến nghị dùng chế độ `edge`; nếu chất lượng phụ đề chưa đạt, hãy chuyển sang chế độ `whisper`.

> Lưu ý:
>
> 1. Ở chế độ whisper, cần tải model từ HuggingFace, dung lượng khoảng 3 GB, hãy đảm bảo mạng ổn định
> 2. Nếu để trống, hệ thống sẽ không tạo phụ đề

> Vì HuggingFace không truy cập được ở Trung Quốc, có thể dùng các cách sau để tải file model `whisper-large-v3`

Link tải:

- Baidu Netdisk: https://pan.baidu.com/s/11h3Q6tsDtjQKTjUu3sc5cA?pwd=xjs9
- Quark Netdisk: https://pan.quark.cn/s/3ee3d991d64b

Sau khi tải model, giải nén và đặt toàn bộ thư mục vào `.\MoneyPrinterTurbo\models`.
Đường dẫn cuối cùng nên có dạng: `.\MoneyPrinterTurbo\models\whisper-large-v3`

```
MoneyPrinterTurbo
  ├─models
  │   └─whisper-large-v3
  │          config.json
  │          model.bin
  │          preprocessor_config.json
  │          tokenizer.json
  │          vocabulary.json
```

## Nhạc nền 🎵

Nhạc nền cho video nằm trong thư mục `resource/songs` của dự án.

> Dự án hiện bao gồm một số nhạc mặc định lấy từ video YouTube. Nếu có vấn đề bản quyền, vui lòng xóa chúng.

## Font phụ đề 🅰

Font dùng để render phụ đề video nằm trong thư mục `resource/fonts` của dự án; bạn cũng có thể thêm font riêng.

## Câu hỏi thường gặp 🤔

### ❓RuntimeError: No ffmpeg exe could be found

Thông thường, ffmpeg sẽ được tự động tải và phát hiện.
Tuy nhiên, nếu môi trường của bạn gặp vấn đề khiến việc tự tải thất bại, có thể gặp lỗi sau:

```
RuntimeError: No ffmpeg exe could be found.
Install ffmpeg on your system, or set the IMAGEIO_FFMPEG_EXE environment variable.
```

Trong trường hợp này, bạn có thể tải ffmpeg từ https://www.gyan.dev/ffmpeg/builds/, giải nén và đặt `ffmpeg_path` thành đường dẫn cài đặt thực tế.

```toml
[app]
# Đặt theo đường dẫn thực tế của bạn, lưu ý dấu phân tách đường dẫn Windows là \\
ffmpeg_path = "C:\\Users\\harry\\Downloads\\ffmpeg.exe"
```

### ❓ImageMagick is not installed on your computer

> **Lỗi này không còn áp dụng cho phiên bản hiện tại.**
>
> Từ khi dự án nâng cấp lên **MoviePy 2.x**, việc render phụ đề dùng **Pillow** thay vì ImageMagick. Bạn không cần cài ImageMagick. Nếu vẫn thấy lỗi này, có thể bạn đang chạy mã nguồn phiên bản cũ; hãy chạy `git pull` để cập nhật, hoặc dùng `update.bat` trên Windows.

### ❓OSError: [Errno 24] Too many open files

Vấn đề này do giới hạn số lượng file được mở của hệ thống. Có thể xử lý bằng cách tăng giới hạn open file của hệ thống.

Kiểm tra giới hạn hiện tại:

```shell
ulimit -n
```

Nếu giới hạn quá thấp, có thể tăng lên, ví dụ:

```shell
ulimit -n 10240
```

### ❓Tải model Whisper thất bại với lỗi sau

```
LocalEntryNotFoundError: Cannot find an appropriate cached snapshot folder for the specified revision on the local disk and
outgoing traffic has been disabled.
To enable repo look-ups and downloads online, pass 'local_files_only=False' as input.
```

hoặc

```
An error occurred while synchronizing the model Systran/faster-whisper-large-v3 from the Hugging Face Hub:
An error happened while trying to locate the files on the Hub and we cannot find the appropriate snapshot folder for the
specified revision on the local disk. Please check your internet connection and try again.
Trying to load the model directly from the local cache, if it exists.
```

Cách xử lý: [Nhấn để xem cách tải model thủ công từ netdisk](#tạo-phụ-đề-)

## Phản hồi & góp ý 📢

- Bạn có thể gửi [issue](https://github.com/harry0703/MoneyPrinterTurbo/issues) hoặc
  [pull request](https://github.com/harry0703/MoneyPrinterTurbo/pulls).

## Giấy phép 📝

Nhấn để xem file [`LICENSE`](LICENSE)

## Lịch sử Star

[![Star History Chart](https://api.star-history.com/svg?repos=harry0703/MoneyPrinterTurbo&type=Date)](https://star-history.com/#harry0703/MoneyPrinterTurbo&Date)
