using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace LiveScreenTranslatorLauncher
{
    internal static class Program
    {
        [DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();

        [STAThread]
        private static int Main(string[] args)
        {
            try { SetProcessDPIAware(); } catch { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string baseDir = AppDomain.CurrentDomain.BaseDirectory;

            if (args.Length > 0 && string.Equals(args[0], "--guide", StringComparison.OrdinalIgnoreCase))
            {
                Application.Run(new GuideForm(baseDir));
                return 0;
            }

            if (args.Length > 0 && string.Equals(args[0], "--uninstall", StringComparison.OrdinalIgnoreCase))
            {
                RunUninstall(baseDir);
                return 0;
            }

            LaunchBackgroundApp(baseDir);
            return 0;
        }

        private static void LaunchBackgroundApp(string baseDir)
        {
            string pythonw = Path.Combine(baseDir, "python", "pythonw.exe");
            string mainPy = Path.Combine(baseDir, "app", "main.py");
            if (!File.Exists(pythonw) || !File.Exists(mainPy))
            {
                MessageBox.Show(
                    "קובצי התוכנה חסרים. מומלץ להריץ את ההתקנה מחדש.",
                    "YosTranslate",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning,
                    MessageBoxDefaultButton.Button1,
                    MessageBoxOptions.RtlReading | MessageBoxOptions.RightAlign
                );
                return;
            }

            var psi = new ProcessStartInfo
            {
                FileName = pythonw,
                Arguments = "\"" + mainPy + "\"",
                WorkingDirectory = Path.Combine(baseDir, "app"),
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            Process.Start(psi);
        }

        private static void RunUninstall(string baseDir)
        {
            var confirm = MessageBox.Show(
                "האם להסיר את YosTranslate מן המחשב?\nפעולה זו תסגור את התוכנה, תסיר אותה מהפעלת Windows ותמחק את קובצי התוכנה והמודל המקומי.",
                "הסרת YosTranslate",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2,
                MessageBoxOptions.RtlReading | MessageBoxOptions.RightAlign
            );

            if (confirm != DialogResult.Yes) return;

            try
            {
                string localData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LiveScreenTranslator");
                string pidFile = Path.Combine(localData, "app.pid");
                if (File.Exists(pidFile))
                {
                    int pid;
                    if (int.TryParse(File.ReadAllText(pidFile).Trim(), out pid))
                    {
                        try { Process.GetProcessById(pid).Kill(); } catch { }
                    }
                }

                // Kill any pythonw running from this baseDir
                foreach (var proc in Process.GetProcessesByName("pythonw"))
                {
                    try
                    {
                        if (proc.MainModule != null && proc.MainModule.FileName.StartsWith(baseDir, StringComparison.OrdinalIgnoreCase))
                        {
                            proc.Kill();
                        }
                    }
                    catch { }
                }

                Thread.Sleep(400);

                // Remove Startup registry & Start Menu shortcuts
                using (var runKey = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run", true))
                {
                    if (runKey != null) runKey.DeleteValue("LiveScreenTranslator", false);
                }
                using (var uninst = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall", true))
                {
                    if (uninst != null) uninst.DeleteSubKeyTree("LiveScreenTranslator", false);
                }

                string startupLnk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "YosTranslate.lnk");
                if (File.Exists(startupLnk)) File.Delete(startupLnk);
                string oldStartup = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "LiveScreenTranslator.lnk");
                if (File.Exists(oldStartup)) File.Delete(oldStartup);

                string startMenuDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "YosTranslate");
                if (Directory.Exists(startMenuDir)) Directory.Delete(startMenuDir, true);

                if (Directory.Exists(localData)) Directory.Delete(localData, true);

                // Schedule cleanup of baseDir after launcher exits
                string cleanPath = baseDir.TrimEnd('\\');
                var cmd = new ProcessStartInfo
                {
                    FileName = "cmd.exe",
                    Arguments = "/c ping 127.0.0.1 -n 3 >nul & rmdir /s /q \"" + cleanPath + "\"",
                    WorkingDirectory = Path.GetTempPath(),
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };
                Process.Start(cmd);

                MessageBox.Show(
                    "YosTranslate הוסר בהצלחה מהמחשב.",
                    "ההסרה הושלמה",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information,
                    MessageBoxDefaultButton.Button1,
                    MessageBoxOptions.RtlReading | MessageBoxOptions.RightAlign
                );
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "חלק מהקבצים לא הוסרו אוטומטית: " + ex.Message,
                    "שגיאה בהסרה",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning,
                    MessageBoxDefaultButton.Button1,
                    MessageBoxOptions.RtlReading | MessageBoxOptions.RightAlign
                );
            }
        }
    }

    internal sealed class GuideForm : Form
    {
        private readonly float _dpi;
        private int S(int px) { return (int)Math.Round(px * _dpi); }

        public GuideForm(string baseDir)
        {
            using (var g = CreateGraphics()) { _dpi = g.DpiX / 96f; }
            if (_dpi < 1f) _dpi = 1f;

            AutoScaleMode = AutoScaleMode.None;
            Text = "איך משתמשים? — YosTranslate";
            RightToLeft = RightToLeft.Yes;
            RightToLeftLayout = false;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(S(680), S(500));
            BackColor = Color.FromArgb(18, 20, 24);
            ForeColor = Color.FromArgb(242, 244, 248);
            Font = new Font("Segoe UI", 10f);

            string icoPath = Path.Combine(baseDir, "assets", "icon.ico");
            if (File.Exists(icoPath))
            {
                try { Icon = new Icon(icoPath); } catch { }
            }

            string pngPath = Path.Combine(baseDir, "assets", "icon.png");
            if (File.Exists(pngPath))
            {
                var logoPic = new PictureBox
                {
                    Location = new Point(S(32), S(16)),
                    Size = new Size(S(165), S(48)),
                    SizeMode = PictureBoxSizeMode.Zoom,
                    BackColor = Color.Transparent,
                    Image = Image.FromFile(pngPath)
                };
                Controls.Add(logoPic);
            }

            var title = new Label
            {
                Text = "מדריך שימוש מהיר — YosTranslate!",
                Font = new Font("Segoe UI", 14.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(62, 186, 176),
                Location = new Point(S(210), S(24)),
                Size = new Size(S(438), S(36)),
                TextAlign = ContentAlignment.MiddleRight
            };
            Controls.Add(title);

            var desc = new Label
            {
                Text = "התוכנה פועלת כעת ברקע. להפעלה או להפסקה של התרגום החי על המסך בכל עת,\nלחצו במקביל על Ctrl הימני ועל מקש חץ שמאלה (←) בצד הימני של המקלדת.\nלחיצה נוספת תכבה את התרגום באופן מיידי.",
                Font = new Font("Segoe UI", 10f),
                ForeColor = Color.FromArgb(190, 198, 210),
                Location = new Point(S(32), S(72)),
                Size = new Size(S(616), S(70)),
                TextAlign = ContentAlignment.TopRight
            };
            Controls.Add(desc);

            var picBox = new PictureBox
            {
                Location = new Point(S(40), S(150)),
                Size = new Size(S(600), S(268)),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.FromArgb(22, 25, 30),
                BorderStyle = BorderStyle.None
            };
            string gifPath = Path.Combine(baseDir, "assets", "guide.gif");
            if (File.Exists(gifPath))
            {
                picBox.Image = Image.FromFile(gifPath);
            }
            Controls.Add(picBox);

            var btn = new Button
            {
                Text = "הבנתי, סגור מדריך",
                Location = new Point(S(32), S(438)),
                Size = new Size(S(210), S(42)),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(42, 168, 158),
                ForeColor = Color.FromArgb(245, 248, 250),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            btn.FlatAppearance.BorderSize = 0;
            btn.Click += (s, e) => Close();
            Controls.Add(btn);
        }
    }
}
