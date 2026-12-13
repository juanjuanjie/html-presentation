using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;

class Launcher {
    static readonly Assembly App = Assembly.GetExecutingAssembly();

    static void WriteStarter(string path) {
        string pending = path + "." + Guid.NewGuid();
        try {
            using (var input = App.GetManifestResourceStream("start.exe"))
            using (var output = File.Create(pending)) input.CopyTo(output);
            try { File.Move(pending, path); }
            catch (IOException) {
                if (!File.Exists(path)) throw;
                File.Replace(pending, path, null);
            }
        } finally { File.Delete(pending); }
    }

    static string Install(string root, string menu) {
        string version;
        using (var reader = new StreamReader(App.GetManifestResourceStream("version.txt")))
            version = reader.ReadToEnd().Trim();
        string content = Path.Combine(root, version);
        using (var payload = App.GetManifestResourceStream("renderer.zip")) {
            if (payload == null) return content; // Start menu launcher
            if (!Directory.Exists(content)) {
                Console.WriteLine("正在安装 HTML创作工作台和本地渲染环境…");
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
            WriteStarter(Path.Combine(menu, "HTML创作工作台.exe"));
            string previous = Path.Combine(menu, "HTML 创作工作台.exe");
            if (File.Exists(previous)) WriteStarter(previous);
            // Existing Start menu pins should launch the upgraded studio too.
            string legacy = Path.Combine(menu, "HTML Studio 本地渲染.exe");
            if (File.Exists(legacy)) WriteStarter(legacy);
        }
        return content;
    }

    static int Main(string[] args) {
        try {
            Console.OutputEncoding = Encoding.UTF8;
            string content = Install(
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HTMLPresentationStudio"),
                Environment.GetFolderPath(Environment.SpecialFolder.Programs));
            if (Array.IndexOf(args, "--install-only") >= 0) {
                Console.WriteLine(content);
                return 0;
            }
            Console.WriteLine("正在打开 HTML创作工作台。使用期间请保留本窗口。");
            var start = new ProcessStartInfo(Path.Combine(content, "runtime", "python.exe"), "-E -s server.py") {
                WorkingDirectory = content, UseShellExecute = false
            };
            using (var service = Process.Start(start)) {
                service.WaitForExit();
                if (service.ExitCode != 0) throw new Exception("工作台启动失败，请重新运行离线安装包。");
            }
            return 0;
        } catch (Exception e) {
            Console.Error.WriteLine(e.Message);
            if (!Console.IsInputRedirected) { Console.WriteLine("按回车关闭。"); Console.ReadLine(); }
            return 1;
        }
    }
}
