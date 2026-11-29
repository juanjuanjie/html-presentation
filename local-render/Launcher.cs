using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;

class Launcher {
    static readonly Assembly App = Assembly.GetExecutingAssembly();

    static string Install(string root, string menu) {
        string version;
        using (var reader = new StreamReader(App.GetManifestResourceStream("version.txt")))
            version = reader.ReadToEnd().Trim();
        string content = Path.Combine(root, version);
        using (var payload = App.GetManifestResourceStream("renderer.zip")) {
            if (payload == null) return content; // Start menu launcher
            if (!Directory.Exists(content)) {
                Console.WriteLine("正在解压本地渲染环境…");
                Directory.CreateDirectory(root);
                string staging = Path.Combine(root, Path.GetRandomFileName());
                Directory.CreateDirectory(staging);
                try {
                    using (var archive = new ZipArchive(payload, ZipArchiveMode.Read))
                        archive.ExtractToDirectory(staging);
                    try { Directory.Move(staging, content); }
                    catch (IOException) { if (!Directory.Exists(content)) throw; }
                } finally { if (Directory.Exists(staging)) Directory.Delete(staging, true); }
            }
            Directory.CreateDirectory(menu);
            string shortcut = Path.Combine(menu, "HTML Studio 本地渲染.exe");
            string pending = shortcut + "." + Guid.NewGuid();
            try {
                using (var input = App.GetManifestResourceStream("start.exe"))
                using (var output = File.Create(pending)) input.CopyTo(output);
                if (File.Exists(shortcut)) File.Replace(pending, shortcut, null);
                else File.Move(pending, shortcut);
            } finally { File.Delete(pending); }
        }
        return content;
    }

    static int Main() {
        try {
            Console.OutputEncoding = Encoding.UTF8;
            string content = Install(
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HTMLPresentationStudio"),
                Environment.GetFolderPath(Environment.SpecialFolder.Programs));
            Console.WriteLine("正在打开本地渲染页，请在下载成片后关闭本窗口。");
            var start = new ProcessStartInfo(Path.Combine(content, "runtime", "python.exe"), "-E -s server.py") {
                WorkingDirectory = content, UseShellExecute = false
            };
            using (var service = Process.Start(start)) {
                service.WaitForExit();
                if (service.ExitCode != 0) throw new Exception("渲染服务启动失败，请重新运行离线安装包。");
            }
            return 0;
        } catch (Exception e) {
            Console.Error.WriteLine(e.Message);
            if (!Console.IsInputRedirected) { Console.WriteLine("按回车关闭。"); Console.ReadLine(); }
            return 1;
        }
    }
}
