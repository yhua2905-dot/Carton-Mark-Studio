CartonMark Studio - Windows 11 build kit

重要：本压缩包是 Windows EXE 构建包，不是已经编译好的 EXE。当前构建环境无法运行 Windows 原生编译器，因此不能诚实地把它称为已完成的 EXE。

最简构建步骤：
1. Windows 11 安装 Python 3.11 x64（安装时勾选 Add Python to PATH）。
2. 解压本文件夹。
3. 双击 build_windows.bat，等待构建结束。
4. EXE 位于 dist\CartonMarkStudio\CartonMarkStudio.exe。请保留同目录文件，不要只单独复制 EXE。
5. 双击 EXE 后浏览器会打开 http://127.0.0.1:8765。关闭黑色控制台窗口即可退出。

OCR：图片/扫描 PDF 需要 Tesseract。可运行 setup_ocr_optional.bat 安装；安装后重启程序。
Word/Excel：为尽量保留分页和版面，建议另装 LibreOffice；没有它时 DOCX/XLSX 会使用近似布局，旧版 DOC/XLS 解析受限。

当前原型限制：每个文件目前主要展示第一页；OCR/复杂版式/低清晰度内容仍需人工核对。SVG 文字对象为独立 text 元素。

隐私：上传文件在本机 localhost 服务内处理，解析后会尝试删除临时上传副本；原始文件不会发送到云端。
