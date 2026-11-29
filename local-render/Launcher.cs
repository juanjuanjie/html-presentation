using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;

class Launcher {
    const string UvVersion = "0.11.16";
    const string ArchiveHash = "dd9d6d6554bfab265bfa98aa8e8a406c5c3a7b97582f93de1f4d48d9154a0395";

    static string Hash(Stream data) {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
    }

    static string PrepareUv(string root) {
        string tool = Path.Combine(root, "uv-" + UvVersion + ".exe");
        if (File.Exists(tool)) return tool;
        string zip = Path.GetTempFileName(), staging = tool + "." + Guid.NewGuid();
        try {
            Console.WriteLine("正在下载并验证本地运行工具…");
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            using (var client = new WebClient())
                client.DownloadFile("https://github.com/astral-sh/uv/releases/download/" + UvVersion + "/uv-x86_64-pc-windows-msvc.zip", zip);
            using (var input = File.OpenRead(zip))
                if (Hash(input) != ArchiveHash) throw new IOException("运行工具校验失败，请重试。");
            using (var archive = ZipFile.OpenRead(zip))
                archive.Entries.Single(e => e.Name == "uv.exe").ExtractToFile(staging);
            if (!File.Exists(tool)) File.Move(staging, tool);
            return tool;
        } finally { File.Delete(zip); File.Delete(staging); }
    }

    static int Main(string[] args) {
        try {
            Console.OutputEncoding = Encoding.UTF8;
            var assembly = Assembly.GetExecutingAssembly();
            string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HTMLPresentationStudio");
            Directory.CreateDirectory(root);
            string content;
            using (var payload = assembly.GetManifestResourceStream("renderer.zip")) {
                content = Path.Combine(root, Hash(payload).Substring(0, 16));
                if (!Directory.Exists(content)) {
                    string temp = content + "." + Guid.NewGuid();
                    Directory.CreateDirectory(temp);
                    try {
                        payload.Position = 0;
                        using (var archive = new ZipArchive(payload, ZipArchiveMode.Read))
                            archive.ExtractToDirectory(temp);
                        if (!Directory.Exists(content)) Directory.Move(temp, content);
                    } finally { if (Directory.Exists(temp)) Directory.Delete(temp, true); }
                }
            }
            string uv = PrepareUv(root);
            string menu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "HTML Studio 本地渲染.exe");
            if (!String.Equals(menu, assembly.Location, StringComparison.OrdinalIgnoreCase))
                File.Copy(assembly.Location, menu, true);
            Console.WriteLine("正在准备渲染环境。页面打开后请保留本窗口，先下载成片再关闭。");
            var start = new ProcessStartInfo(uv, "run --no-config --python 3.12 --script server.py") {
                WorkingDirectory = content, UseShellExecute = false
            };
            using (var service = Process.Start(start)) {
                service.WaitForExit();
                if (service.ExitCode != 0) throw new Exception("配置或启动失败，请检查网络后重新运行。");
            }
            return 0;
        } catch (Exception e) {
            Console.Error.WriteLine(e.Message);
            if (!Console.IsInputRedirected) { Console.WriteLine("按回车关闭。"); Console.ReadLine(); }
            return 1;
        }
    }
}
