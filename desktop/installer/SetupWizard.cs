using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

namespace LiveScreenTranslatorSetup
{
    internal static class Program
    {
        [DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();

        [STAThread]
        private static int Main(string[] args)
        {
            try { SetProcessDPIAware(); } catch { }
            try
            {
                ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072 | SecurityProtocolType.Tls12;
            }
            catch { }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string layoutTestDir = null;
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (string.Equals(args[i], "--layout-test", StringComparison.OrdinalIgnoreCase))
                {
                    layoutTestDir = args[i + 1];
                }
            }

            using (var form = new WizardForm(layoutTestDir))
            {
                if (!string.IsNullOrEmpty(layoutTestDir))
                {
                    form.Show();
                    form.RunLayoutTest(layoutTestDir);
                    return 0;
                }
                Application.Run(form);
            }
            return 0;
        }
    }

    internal sealed class SubStream : Stream
    {
        private readonly Stream _inner;
        private readonly long _offset;
        private readonly long _length;
        private long _pos;

        public SubStream(Stream inner, long offset, long length)
        {
            _inner = inner;
            _offset = offset;
            _length = length;
            _inner.Seek(_offset, SeekOrigin.Begin);
        }

        public override bool CanRead { get { return true; } }
        public override bool CanSeek { get { return true; } }
        public override bool CanWrite { get { return false; } }
        public override long Length { get { return _length; } }
        public override long Position
        {
            get { return _pos; }
            set { Seek(value, SeekOrigin.Begin); }
        }

        public override int Read(byte[] buffer, int offset, int count)
        {
            long remaining = _length - _pos;
            if (remaining <= 0) return 0;
            if (count > remaining) count = (int)remaining;
            _inner.Seek(_offset + _pos, SeekOrigin.Begin);
            int read = _inner.Read(buffer, offset, count);
            _pos += read;
            return read;
        }

        public override long Seek(long offset, SeekOrigin origin)
        {
            long target;
            if (origin == SeekOrigin.Begin) target = offset;
            else if (origin == SeekOrigin.Current) target = _pos + offset;
            else target = _length + offset;
            if (target < 0) target = 0;
            if (target > _length) target = _length;
            _pos = target;
            return _pos;
        }

        public override void Flush() { }
        public override void SetLength(long value) { throw new NotSupportedException(); }
        public override void Write(byte[] buffer, int offset, int count) { throw new NotSupportedException(); }
    }

    internal sealed class RoundedButton : Button
    {
        public Color FillColor { get; set; }
        public Color HoverColor { get; set; }
        public Color BorderColor { get; set; }
        public int CornerRadius { get; set; }
        private bool _hover;

        public RoundedButton()
        {
            CornerRadius = 12;
            FlatStyle = FlatStyle.Flat;
            FlatAppearance.BorderSize = 0;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
            Cursor = Cursors.Hand;
        }

        protected override void OnMouseEnter(EventArgs e) { _hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { _hover = false; Invalidate(); base.OnMouseLeave(e); }

        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            e.Graphics.Clear(Parent != null ? Parent.BackColor : BackColor);

            Rectangle rect = new Rectangle(1, 1, Width - 3, Height - 3);
            using (GraphicsPath path = WizardForm.CreateRoundPath(rect, CornerRadius))
            {
                Color c = Enabled ? (_hover ? HoverColor : FillColor) : Color.FromArgb(36, 40, 48);
                using (var brush = new SolidBrush(c))
                {
                    e.Graphics.FillPath(brush, path);
                }
                if (BorderColor.A > 0)
                {
                    using (var pen = new Pen(BorderColor, 1.3f))
                    {
                        e.Graphics.DrawPath(pen, path);
                    }
                }
            }

            TextFormatFlags flags = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.RightToLeft;
            TextRenderer.DrawText(e.Graphics, Text, Font, rect, Enabled ? ForeColor : Color.FromArgb(130, 145, 168), flags);
        }
    }

    internal sealed class GlowProgressBar : Control
    {
        private int _value;
        public int Value
        {
            get { return _value; }
            set
            {
                int v = Math.Max(0, Math.Min(100, value));
                if (v != _value)
                {
                    _value = v;
                    Invalidate();
                }
            }
        }

        public GlowProgressBar()
        {
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            e.Graphics.Clear(Parent != null ? Parent.BackColor : Color.FromArgb(18, 20, 23));

            Rectangle track = new Rectangle(0, 0, Width - 1, Height - 1);
            using (var trackPath = WizardForm.CreateRoundPath(track, Height / 2))
            using (var trackBrush = new SolidBrush(Color.FromArgb(26, 29, 36)))
            using (var borderPen = new Pen(Color.FromArgb(46, 52, 62), 1f))
            {
                e.Graphics.FillPath(trackBrush, trackPath);
                e.Graphics.DrawPath(borderPen, trackPath);
            }

            if (_value > 0)
            {
                int fillW = Math.Max(Height, (int)Math.Round((Width - 2) * (_value / 100.0)));
                Rectangle fill = new Rectangle(1, 1, fillW, Height - 3);
                using (var fillPath = WizardForm.CreateRoundPath(fill, (Height - 2) / 2))
                using (var grad = new LinearGradientBrush(fill, Color.FromArgb(44, 156, 146), Color.FromArgb(37, 88, 148), 0f))
                {
                    e.Graphics.FillPath(grad, fillPath);
                }
            }
        }
    }

    internal sealed class WizardForm : Form
    {
        private static readonly Color BgWindow = Color.FromArgb(18, 20, 23);
        private static readonly Color BgCard = Color.FromArgb(25, 28, 34);
        private static readonly Color BorderSubtle = Color.FromArgb(44, 49, 58);
        private static readonly Color AccentTurquoise = Color.FromArgb(44, 156, 146);
        private static readonly Color AccentTurquoiseHover = Color.FromArgb(54, 176, 165);
        private static readonly Color AccentBlue = Color.FromArgb(37, 88, 148);
        private static readonly Color TextPrimary = Color.FromArgb(243, 244, 246);
        private static readonly Color TextSecondary = Color.FromArgb(156, 163, 175);

        private readonly float _dpi;
        private long _payloadOffset = -1;
        private long _payloadLength = -1;
        private bool _isOfflinePackage;
        private bool _isGoogleOnlinePackage;
        private bool _isInstalling;

        private readonly Panel[] _pages = new Panel[4];
        private readonly Label[] _stepPills = new Label[4];

        private Label _lblEditionBadge;
        private TextBox _txtPath;
        private CheckBox _chkStartup;
        private CheckBox _chkStartMenu;
        private CheckBox _chkDesktop;

        private GlowProgressBar _progressBar;
        private Label _lblProgressPct;
        private Label _lblProgressStatus;
        private Label _lblProgressDetail;
        private RoundedButton _btnRetry;

        private PictureBox _gifBox;
        private Image _gifImage;

        public WizardForm(string layoutTestDir)
        {
            using (var g = CreateGraphics())
            {
                _dpi = g.DpiX / 96f;
            }
            if (_dpi < 1f) _dpi = 1f;

            AutoScaleMode = AutoScaleMode.None;
            Text = "אשף ההתקנה — YosTranslate";
            RightToLeft = RightToLeft.Yes;
            RightToLeftLayout = false;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(S(820), S(600));
            BackColor = BgWindow;
            ForeColor = TextPrimary;
            Font = new Font("Segoe UI", 10f);

            LoadEmbeddedIcon();
            DetectPayload();
            BuildHeader();
            BuildPage1Welcome();
            BuildPage2Options();
            BuildPage3Progress();
            BuildPage4Complete();

            ShowStep(1);
        }

        private int S(int px) { return (int)Math.Round(px * _dpi); }
        private Point P(int x, int y) { return new Point(S(x), S(y)); }
        private Size Z(int w, int h) { return new Size(S(w), S(h)); }

        private void LoadEmbeddedIcon()
        {
            try
            {
                using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("icon.ico"))
                {
                    if (s != null) Icon = new Icon(s);
                }
            }
            catch { }
        }

        private Image LoadEmbeddedImage(string name)
        {
            try
            {
                var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
                if (s != null) return Image.FromStream(s);
            }
            catch { }
            return null;
        }

        private void DetectPayload()
        {
            try
            {
                string exe = Application.ExecutablePath;
                using (var fs = new FileStream(exe, FileMode.Open, FileAccess.Read, FileShare.Read))
                {
                    if (fs.Length < 16) return;
                    fs.Seek(-16, SeekOrigin.End);
                    byte[] tail = new byte[16];
                    fs.Read(tail, 0, 16);
                    string magic = System.Text.Encoding.ASCII.GetString(tail, 0, 8);
                    if (magic == "LSTPKG01")
                    {
                        long len = BitConverter.ToInt64(tail, 8);
                        long offset = fs.Length - 16 - len;
                        if (offset > 0 && len > 0)
                        {
                            _payloadOffset = offset;
                            _payloadLength = len;
                            using (var sub = new SubStream(fs, offset, len))
                            using (var zip = new ZipArchive(sub, ZipArchiveMode.Read, true))
                            {
                                foreach (var entry in zip.Entries)
                                {
                                    string norm = entry.FullName.Replace('\\', '/');
                                    if (norm.StartsWith("models/", StringComparison.OrdinalIgnoreCase) && entry.Length > 50000000)
                                    {
                                        _isOfflinePackage = true;
                                    }
                                    if (norm.Equals("app/google_translator.py", StringComparison.OrdinalIgnoreCase))
                                    {
                                        _isGoogleOnlinePackage = true;
                                    }
                                }
                            }
                        }
                    }
                }
            }
            catch { }
        }

        public static GraphicsPath CreateRoundPath(Rectangle rect, int radius)
        {
            int d = radius * 2;
            var path = new GraphicsPath();
            path.AddArc(rect.X, rect.Y, d, d, 180, 90);
            path.AddArc(rect.Right - d, rect.Y, d, d, 270, 90);
            path.AddArc(rect.Right - d, rect.Bottom - d, d, d, 0, 90);
            path.AddArc(rect.X, rect.Bottom - d, d, d, 90, 90);
            path.CloseFigure();
            return path;
        }

        private Panel CreateCard(int x, int y, int w, int h)
        {
            var card = new Panel
            {
                Location = P(x, y),
                Size = Z(w, h),
                BackColor = BgCard
            };
            card.Paint += (s, e) =>
            {
                e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                var r = new Rectangle(0, 0, card.Width - 1, card.Height - 1);
                using (var p = CreateRoundPath(r, S(14)))
                using (var borderBrush = new LinearGradientBrush(r, Color.FromArgb(125, 44, 156, 146), Color.FromArgb(125, 37, 88, 148), 35f))
                using (var pen = new Pen(borderBrush, 1.3f))
                {
                    e.Graphics.DrawPath(pen, p);
                }
            };
            return card;
        }

        private void BuildHeader()
        {
            var topBar = new Panel
            {
                Location = P(0, 0),
                Size = Z(820, 74),
                BackColor = Color.FromArgb(22, 25, 31)
            };
            topBar.Paint += (s, e) =>
            {
                using (var pen = new Pen(BorderSubtle, 1f))
                {
                    e.Graphics.DrawLine(pen, 0, topBar.Height - 1, topBar.Width, topBar.Height - 1);
                }
            };

            var topLogo = new PictureBox
            {
                Location = P(618, 12),
                Size = Z(176, 50),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.Transparent,
                Image = LoadEmbeddedImage("icon.png")
            };
            topBar.Controls.Add(topLogo);

            string[] names = { "1. ברוכים הבאים", "2. הגדרות", "3. התקנה", "4. מדריך שימוש" };
            int pillW = 108;
            int gap = 8;
            int startX = 28;
            for (int i = 0; i < 4; i++)
            {
                int visualIdx = 3 - i;
                var lbl = new Label
                {
                    Text = names[visualIdx],
                    Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                    Location = P(startX + i * (pillW + gap), 23),
                    Size = Z(pillW, 28),
                    TextAlign = ContentAlignment.MiddleCenter,
                    ForeColor = TextSecondary,
                    BackColor = Color.FromArgb(30, 34, 42)
                };
                _stepPills[visualIdx] = lbl;
                topBar.Controls.Add(lbl);
            }

            Controls.Add(topBar);
        }

        private void BuildPage1Welcome()
        {
            var page = new Panel { Location = P(0, 74), Size = Z(820, 526), BackColor = BgWindow };
            var heroCard = CreateCard(30, 24, 760, 404);

            var iconPic = new PictureBox
            {
                Location = P(524, 30),
                Size = Z(208, 62),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.Transparent,
                Image = LoadEmbeddedImage("icon.png")
            };
            heroCard.Controls.Add(iconPic);

            var h1 = new Label
            {
                Text = "ברוכים הבאים ל-YosTranslate!",
                Font = new Font("Segoe UI", 16.5f, FontStyle.Bold),
                ForeColor = TextPrimary,
                Location = P(32, 32),
                Size = Z(478, 38),
                TextAlign = ContentAlignment.MiddleRight
            };
            heroCard.Controls.Add(h1);

            var sub = new Label
            {
                Text = _isGoogleOnlinePackage
                    ? "תרגום מסך חי מאנגלית לעברית במהירות שיא (חלקיק שנייה) דרך מנוע Google Translate\nללא צורך בחשבון או מפתח API — כולל גיבוי אוטומטי מלא למודל מקומי במחשב."
                    : "תרגום מסך חי מאנגלית לעברית בזמן אמת — מקומי לחלוטין על המחשב שלך,\nללא שליחת מידע לשרתים חיצוניים וללא צורך בחשבון או מפתח API.",
                Font = new Font("Segoe UI", 10f),
                ForeColor = TextSecondary,
                Location = P(32, 76),
                Size = Z(592, 50),
                TextAlign = ContentAlignment.TopRight
            };
            heroCard.Controls.Add(sub);

            _lblEditionBadge = new Label
            {
                Text = (_isOfflinePackage && _isGoogleOnlinePackage)
                    ? "מהדורת Google אונליין (חבילה מלאה) — מנוע גוגל המהיר + מודל הגיבוי כלולים בהתקנה (ללא הורדה משרתי מודלים)"
                    : (_isOfflinePackage
                        ? "מהדורת אופליין מלאה — כל הקבצים ומודל הבינה המלאכותית כלולים בפנים (ללא צורך באינטרנט)"
                        : (_isGoogleOnlinePackage
                            ? "מהדורת Google Translate מהירה — תרגום מיידי ברשת (ללא מפתח API) + גיבוי מקומי במחשב"
                            : "מהדורה מקוונת חכמה — האשף יתקין את התוכנה ויוריד את המודל המקומי (~630 MB) באופן חד-פעמי")),
                Font = new Font("Segoe UI", 9.0f, FontStyle.Bold),
                ForeColor = (_isOfflinePackage || _isGoogleOnlinePackage) ? AccentTurquoise : AccentBlue,
                BackColor = Color.FromArgb(22, 25, 31),
                Location = P(32, 144),
                Size = Z(696, 44),
                TextAlign = ContentAlignment.MiddleCenter
            };
            heroCard.Controls.Add(_lblEditionBadge);

            string[] bullets =
            {
                "•  זיהוי ותרגום מיידי על גבי כל חלון או תוכנה (דפדפן, הגדרות, מסמכים ותוכנות שולחניות)",
                "•  גלילה חלקה ב-60 פריימים לשנייה עם התאמת צבע רקע אוטומטית ומסגרת שקופה ללחיצות",
                "•  הפעלה וכיבוי מהירים בכל רגע באמצעות קיצור המקשים: Ctrl ימני + חץ שמאלה (←)"
            };
            for (int i = 0; i < bullets.Length; i++)
            {
                var b = new Label
                {
                    Text = bullets[i],
                    Font = new Font("Segoe UI", 9.6f),
                    ForeColor = Color.FromArgb(215, 227, 242),
                    Location = P(32, 212 + i * 44),
                    Size = Z(696, 34),
                    TextAlign = ContentAlignment.MiddleRight
                };
                heroCard.Controls.Add(b);
            }

            page.Controls.Add(heroCard);

            var btnNext = new RoundedButton
            {
                Text = "המשך לבחירת מיקום  ←",
                Location = P(30, 452),
                Size = Z(240, 46),
                CornerRadius = S(11),
                FillColor = AccentTurquoise,
                HoverColor = AccentTurquoiseHover,
                BorderColor = Color.Transparent,
                ForeColor = Color.FromArgb(9, 17, 28),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };
            btnNext.Click += (s, e) => ShowStep(2);
            page.Controls.Add(btnNext);

            var btnCancel = new RoundedButton
            {
                Text = "ביטול",
                Location = P(670, 452),
                Size = Z(120, 46),
                CornerRadius = S(11),
                FillColor = Color.FromArgb(32, 36, 44),
                HoverColor = Color.FromArgb(42, 47, 58),
                BorderColor = BorderSubtle,
                ForeColor = TextSecondary,
                Font = new Font("Segoe UI", 10f)
            };
            btnCancel.Click += (s, e) => Close();
            page.Controls.Add(btnCancel);

            _pages[0] = page;
            Controls.Add(page);
        }

        private void BuildPage2Options()
        {
            var page = new Panel { Location = P(0, 74), Size = Z(820, 526), BackColor = BgWindow };
            var card = CreateCard(30, 24, 760, 404);

            var title = new Label
            {
                Text = "מיקום ההתקנה ואפשרויות מערכת",
                Font = new Font("Segoe UI", 15f, FontStyle.Bold),
                ForeColor = TextPrimary,
                Location = P(32, 28),
                Size = Z(696, 36),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(title);

            var lblDir = new Label
            {
                Text = "תיקיית ההתקנה במערכת (ברירת מחדל מומלצת):",
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = TextSecondary,
                Location = P(32, 82),
                Size = Z(696, 26),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(lblDir);

            string defaultDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Programs",
                "YosTranslate"
            );
            _txtPath = new TextBox
            {
                Text = defaultDir,
                Location = P(154, 118),
                Size = Z(574, 34),
                Font = new Font("Segoe UI", 9.5f),
                BackColor = Color.FromArgb(18, 20, 24),
                ForeColor = TextPrimary,
                BorderStyle = BorderStyle.FixedSingle,
                RightToLeft = RightToLeft.No
            };
            card.Controls.Add(_txtPath);

            var btnBrowse = new RoundedButton
            {
                Text = "עיון...",
                Location = P(32, 115),
                Size = Z(110, 36),
                CornerRadius = S(10),
                FillColor = Color.FromArgb(32, 36, 44),
                HoverColor = Color.FromArgb(42, 47, 58),
                BorderColor = AccentBlue,
                ForeColor = TextPrimary,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold)
            };
            btnBrowse.Click += (s, e) =>
            {
                using (var dlg = new FolderBrowserDialog())
                {
                    dlg.Description = "בחר תיקייה להתקנת YosTranslate";
                    dlg.SelectedPath = _txtPath.Text;
                    if (dlg.ShowDialog(this) == DialogResult.OK)
                    {
                        string chosen = dlg.SelectedPath;
                        if (!chosen.EndsWith("YosTranslate", StringComparison.OrdinalIgnoreCase))
                        {
                            chosen = Path.Combine(chosen, "YosTranslate");
                        }
                        _txtPath.Text = chosen;
                    }
                }
            };
            card.Controls.Add(btnBrowse);

            var optTitle = new Label
            {
                Text = "הגדרות שילוב והפעלה ב-Windows:",
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = TextSecondary,
                Location = P(32, 180),
                Size = Z(696, 26),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(optTitle);

            _chkStartup = new CheckBox
            {
                Text = "הפעל אוטומטית עם הדלקת המחשב (תיקיית ההפעלה של Windows)",
                Checked = true,
                Location = P(32, 218),
                Size = Z(696, 34),
                ForeColor = TextPrimary,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                CheckAlign = ContentAlignment.MiddleRight,
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(_chkStartup);

            _chkStartMenu = new CheckBox
            {
                Text = "צור קיצורי דרך ומסיר התקנה בתפריט ההתחלה (Start Menu)",
                Checked = true,
                Location = P(32, 262),
                Size = Z(696, 34),
                ForeColor = TextPrimary,
                Font = new Font("Segoe UI", 10f),
                CheckAlign = ContentAlignment.MiddleRight,
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(_chkStartMenu);

            _chkDesktop = new CheckBox
            {
                Text = "צור קיצור דרך גם בשולחן העבודה",
                Checked = false,
                Location = P(32, 306),
                Size = Z(696, 34),
                ForeColor = TextSecondary,
                Font = new Font("Segoe UI", 10f),
                CheckAlign = ContentAlignment.MiddleRight,
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(_chkDesktop);

            page.Controls.Add(card);

            var btnInstall = new RoundedButton
            {
                Text = "התקן והפעל כעת  ←",
                Location = P(30, 452),
                Size = Z(240, 46),
                CornerRadius = S(11),
                FillColor = AccentTurquoise,
                HoverColor = AccentTurquoiseHover,
                BorderColor = Color.Transparent,
                ForeColor = Color.FromArgb(9, 17, 28),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };
            btnInstall.Click += (s, e) => BeginInstallation();
            page.Controls.Add(btnInstall);

            var btnBack = new RoundedButton
            {
                Text = "→  חזרה",
                Location = P(660, 452),
                Size = Z(130, 46),
                CornerRadius = S(11),
                FillColor = Color.FromArgb(32, 36, 44),
                HoverColor = Color.FromArgb(42, 47, 58),
                BorderColor = BorderSubtle,
                ForeColor = TextSecondary,
                Font = new Font("Segoe UI", 10f)
            };
            btnBack.Click += (s, e) => ShowStep(1);
            page.Controls.Add(btnBack);

            _pages[1] = page;
            Controls.Add(page);
        }

        private void BuildPage3Progress()
        {
            var page = new Panel { Location = P(0, 74), Size = Z(820, 526), BackColor = BgWindow };
            var card = CreateCard(30, 24, 760, 404);

            var title = new Label
            {
                Text = "מתקין את YosTranslate במערכת...",
                Font = new Font("Segoe UI", 15.5f, FontStyle.Bold),
                ForeColor = TextPrimary,
                Location = P(32, 36),
                Size = Z(696, 38),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(title);

            _lblProgressPct = new Label
            {
                Text = "0%",
                Font = new Font("Segoe UI", 14f, FontStyle.Bold),
                ForeColor = TextPrimary,
                Location = P(32, 118),
                Size = Z(92, 34),
                TextAlign = ContentAlignment.MiddleLeft,
                RightToLeft = RightToLeft.No
            };
            card.Controls.Add(_lblProgressPct);

            _lblProgressStatus = new Label
            {
                Text = "מתכונן להתקנה...",
                Font = new Font("Segoe UI", 11f, FontStyle.Bold),
                ForeColor = AccentTurquoise,
                Location = P(134, 120),
                Size = Z(594, 32),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(_lblProgressStatus);

            _progressBar = new GlowProgressBar
            {
                Location = P(32, 168),
                Size = Z(696, 20),
                Value = 0
            };
            card.Controls.Add(_progressBar);

            _lblProgressDetail = new Label
            {
                Text = "אנא המתן בזמן שכל הרכיבים נפרסים ומוגדרים.",
                Font = new Font("Segoe UI", 9.5f),
                ForeColor = TextSecondary,
                Location = P(32, 208),
                Size = Z(696, 62),
                TextAlign = ContentAlignment.TopRight
            };
            card.Controls.Add(_lblProgressDetail);

            _btnRetry = new RoundedButton
            {
                Text = "נסה שוב",
                Location = P(32, 296),
                Size = Z(160, 42),
                CornerRadius = S(11),
                FillColor = AccentBlue,
                HoverColor = Color.FromArgb(80, 168, 255),
                BorderColor = Color.Transparent,
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                Visible = false
            };
            _btnRetry.Click += (s, e) => BeginInstallation();
            card.Controls.Add(_btnRetry);

            page.Controls.Add(card);
            _pages[2] = page;
            Controls.Add(page);
        }

        private void BuildPage4Complete()
        {
            var page = new Panel { Location = P(0, 74), Size = Z(820, 526), BackColor = BgWindow };
            var card = CreateCard(30, 18, 760, 418);

            var title = new Label
            {
                Text = "ההתקנה הושלמה בהצלחה! איך משתמשים בתוכנה?",
                Font = new Font("Segoe UI", 14.5f, FontStyle.Bold),
                ForeColor = AccentTurquoise,
                Location = P(32, 18),
                Size = Z(696, 34),
                TextAlign = ContentAlignment.MiddleRight
            };
            card.Controls.Add(title);

            var guideText = new Label
            {
                Text = "התוכנה YosTranslate פועלת כעת ברקע של המחשב ומוכנה לעבודה.\nלהפעלה או להפסקה של התרגום החי בכל רגע, לחצו במקביל על Ctrl ימני + חץ שמאלה (←).\nלחיצה חוזרת מכבה את התרגום מיידית.",
                Font = new Font("Segoe UI", 9.6f),
                ForeColor = TextPrimary,
                Location = P(32, 58),
                Size = Z(696, 72),
                TextAlign = ContentAlignment.TopRight
            };
            card.Controls.Add(guideText);

            _gifImage = LoadEmbeddedImage("guide.gif");
            _gifBox = new PictureBox
            {
                Location = P(80, 136),
                Size = Z(600, 268),
                SizeMode = PictureBoxSizeMode.Zoom,
                BackColor = Color.FromArgb(18, 20, 23),
                Image = _gifImage
            };
            card.Controls.Add(_gifBox);

            page.Controls.Add(card);

            var btnDone = new RoundedButton
            {
                Text = "סיום והתחלת שימוש",
                Location = P(30, 454),
                Size = Z(230, 46),
                CornerRadius = S(11),
                FillColor = AccentTurquoise,
                HoverColor = AccentTurquoiseHover,
                BorderColor = Color.Transparent,
                ForeColor = Color.FromArgb(9, 17, 28),
                Font = new Font("Segoe UI", 10.5f, FontStyle.Bold)
            };
            btnDone.Click += (s, e) => Close();
            page.Controls.Add(btnDone);

            var tip = new Label
            {
                Text = "טיפ: ניתן לפתוח מדריך זה שוב דרך הסמל 'ת' במגש המערכת ליד השעון.",
                Font = new Font("Segoe UI", 9.2f),
                ForeColor = TextSecondary,
                Location = P(274, 462),
                Size = Z(516, 30),
                TextAlign = ContentAlignment.MiddleRight
            };
            page.Controls.Add(tip);

            _pages[3] = page;
            Controls.Add(page);
        }

        private void ShowStep(int step)
        {
            for (int i = 0; i < 4; i++)
            {
                _pages[i].Visible = (i == step - 1);
                if (i == step - 1)
                {
                    _stepPills[i].BackColor = Color.FromArgb(44, 156, 146);
                    _stepPills[i].ForeColor = Color.FromArgb(14, 18, 22);
                }
                else if (i < step - 1)
                {
                    _stepPills[i].BackColor = Color.FromArgb(32, 54, 60);
                    _stepPills[i].ForeColor = TextPrimary;
                }
                else
                {
                    _stepPills[i].BackColor = Color.FromArgb(30, 34, 42);
                    _stepPills[i].ForeColor = TextSecondary;
                }
            }
        }

        private void UpdateProgress(int pct, string status, string detail)
        {
            if (InvokeRequired)
            {
                BeginInvoke((Action)(() => UpdateProgress(pct, status, detail)));
                return;
            }
            _progressBar.Value = pct;
            _lblProgressPct.Text = pct + "%";
            _lblProgressStatus.Text = status;
            _lblProgressDetail.Text = detail;
        }

        private void BeginInstallation()
        {
            if (_isInstalling) return;
            string installDir = _txtPath.Text.Trim();
            if (string.IsNullOrEmpty(installDir))
            {
                MessageBox.Show("אנא בחר תיקיית התקנה תקינה.", "שגיאה", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            bool addStartup = _chkStartup.Checked;
            bool addStartMenu = _chkStartMenu.Checked;
            bool addDesktop = _chkDesktop.Checked;

            _btnRetry.Visible = false;
            _isInstalling = true;
            ShowStep(3);

            Task.Run(() =>
            {
                try
                {
                    PerformInstall(installDir, addStartup, addStartMenu, addDesktop);
                    BeginInvoke((Action)(() =>
                    {
                        _isInstalling = false;
                        ShowStep(4);
                        Activate();
                        BringToFront();
                    }));
                }
                catch (Exception ex)
                {
                    BeginInvoke((Action)(() =>
                    {
                        _isInstalling = false;
                        _lblProgressStatus.Text = "ההתקנה נעצרה עקב שגיאה";
                        _lblProgressDetail.Text = ex.Message;
                        _btnRetry.Visible = true;
                    }));
                }
            });
        }

        private void StopExistingInstance(string installDir)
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
            foreach (var proc in Process.GetProcessesByName("pythonw"))
            {
                try
                {
                    if (proc.MainModule != null && proc.MainModule.FileName.StartsWith(installDir, StringComparison.OrdinalIgnoreCase))
                    {
                        proc.Kill();
                    }
                }
                catch { }
            }
            Thread.Sleep(350);
        }

        private void PerformInstall(string installDir, bool addStartup, bool addStartMenu, bool addDesktop)
        {
            UpdateProgress(3, "סוגר גרסאות קודמות אם קיימות...", "מוודא שאין תהליכי רקע פתוחים של LiveScreenTranslator.");
            StopExistingInstance(installDir);
            Directory.CreateDirectory(installDir);

            if (_payloadOffset < 0)
            {
                throw new InvalidOperationException("קובץ ההתקנה חסר את חבילת הקבצים הפנימית (payload). הורד את קובץ ההתקנה מחדש מהאתר.");
            }

            using (var fs = new FileStream(Application.ExecutablePath, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var sub = new SubStream(fs, _payloadOffset, _payloadLength))
            using (var zip = new ZipArchive(sub, ZipArchiveMode.Read))
            {
                long totalBytes = 0;
                foreach (var entry in zip.Entries) totalBytes += Math.Max(1, entry.Length);

                long doneBytes = 0;
                int maxExtractPct = _isOfflinePackage ? 90 : 40;
                byte[] buffer = new byte[1024 * 128];

                foreach (var entry in zip.Entries)
                {
                    string relPath = entry.FullName.Replace('/', Path.DirectorySeparatorChar);
                    string targetPath = Path.GetFullPath(Path.Combine(installDir, relPath));
                    if (!targetPath.StartsWith(Path.GetFullPath(installDir), StringComparison.OrdinalIgnoreCase))
                        continue;

                    if (string.IsNullOrEmpty(entry.Name))
                    {
                        Directory.CreateDirectory(targetPath);
                        continue;
                    }

                    Directory.CreateDirectory(Path.GetDirectoryName(targetPath));
                    using (var src = entry.Open())
                    using (var dst = new FileStream(targetPath, FileMode.Create, FileAccess.Write, FileShare.None))
                    {
                        int read;
                        while ((read = src.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            dst.Write(buffer, 0, read);
                            doneBytes += read;
                            int pct = 5 + (int)((doneBytes * (maxExtractPct - 5)) / Math.Max(1, totalBytes));
                            string stage = relPath.StartsWith("models", StringComparison.OrdinalIgnoreCase)
                                ? "פורס מודל בינה מלאכותית מקומי (אופליין)..."
                                : "פורס קובצי תוכנה וסביבת הרצה...";
                            UpdateProgress(pct, stage, "מעתיק: " + relPath);
                        }
                    }
                }
            }

            if (!_isOfflinePackage)
            {
                string targetModelDir = Path.Combine(installDir, "models", "nllb-200-600m-int8");
                string legacyModelDir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "LiveScreenTranslator", "models", "nllb-200-600m-int8"
                );
                bool alreadyHasModel = IsModelComplete(targetModelDir) || IsModelComplete(legacyModelDir);

                if (alreadyHasModel)
                {
                    UpdateProgress(90, "מודל התרגום המקומי כבר קיים במחשב", "מדלג על הורדה וממשיך להגדרות המערכת.");
                }
                else
                {
                    DownloadModel(targetModelDir);
                }
            }

            UpdateProgress(94, "מגדיר הפעלה אוטומטית וקיצורי דרך ב-Windows...", "רושם את התוכנה במערכת.");
            string launcherExe = Path.Combine(installDir, "LiveScreenTranslator.exe");
            string iconPath = Path.Combine(installDir, "assets", "icon.ico");

            if (addStartup)
            {
                using (var runKey = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run"))
                {
                    runKey.SetValue("LiveScreenTranslator", "\"" + launcherExe + "\"");
                }
                string startupDir = Environment.GetFolderPath(Environment.SpecialFolder.Startup);
                CreateShortcut(Path.Combine(startupDir, "LiveScreenTranslator.lnk"), launcherExe, "", installDir, iconPath, "תרגום מסך חי מאנגלית לעברית");
            }

            if (addStartMenu)
            {
                string smDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "YosTranslate");
                Directory.CreateDirectory(smDir);
                CreateShortcut(Path.Combine(smDir, "YosTranslate.lnk"), launcherExe, "", installDir, iconPath, "הפעל מתרגם מסך חי");
                CreateShortcut(Path.Combine(smDir, "מדריך שימוש מהיר.lnk"), launcherExe, "--guide", installDir, iconPath, "איך משתמשים ב-YosTranslate");
                CreateShortcut(Path.Combine(smDir, "הסר את YosTranslate.lnk"), launcherExe, "--uninstall", installDir, iconPath, "הסרת התוכנה מהמחשב");
            }

            if (addDesktop)
            {
                string desktopDir = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                CreateShortcut(Path.Combine(desktopDir, "YosTranslate.lnk"), launcherExe, "", installDir, iconPath, "הפעל מתרגם מסך חי");
            }

            using (var uninst = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\LiveScreenTranslator"))
            {
                uninst.SetValue("DisplayName", "YosTranslate");
                uninst.SetValue("DisplayVersion", "1.1.0");
                uninst.SetValue("Publisher", "Yos | YosTranslate");
                uninst.SetValue("DisplayIcon", iconPath);
                uninst.SetValue("InstallLocation", installDir);
                uninst.SetValue("UninstallString", "\"" + launcherExe + "\" --uninstall");
                uninst.SetValue("NoModify", 1, RegistryValueKind.DWord);
                uninst.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }

            UpdateProgress(98, "מפעיל את מתרגם המסך ברקע...", "בעוד רגע ייפתח מדריך השימוש הקצר.");
            Process.Start(new ProcessStartInfo
            {
                FileName = launcherExe,
                WorkingDirectory = installDir,
                UseShellExecute = true
            });
            Thread.Sleep(500);
            UpdateProgress(100, "ההתקנה הושלמה!", "LiveScreenTranslator פועל ברקע.");
        }

        private static bool IsModelComplete(string dir)
        {
            string bin = Path.Combine(dir, "model.bin");
            string sp = Path.Combine(dir, "sentencepiece.bpe.model");
            return File.Exists(bin) && new FileInfo(bin).Length > 100000000 && File.Exists(sp);
        }

        private void DownloadModel(string modelDir)
        {
            Directory.CreateDirectory(modelDir);
            string baseUrl = "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/main";
            string[] files = { "config.json", "shared_vocabulary.txt", "sentencepiece.bpe.model", "model.bin" };

            long estimatedTotal = 630L * 1024 * 1024;
            long downloadedAll = 0;

            for (int idx = 0; idx < files.Length; idx++)
            {
                string fname = files[idx];
                string target = Path.Combine(modelDir, fname);
                string tmp = target + ".part";
                UpdateProgress(42 + idx * 2, "מוריד מודל תרגום מקומי (NLLB-200)...", "מתחבר לשרת עבור " + fname);

                var req = (HttpWebRequest)WebRequest.Create(baseUrl + "/" + fname);
                req.Timeout = 30000;
                req.ReadWriteTimeout = 30000;
                req.UserAgent = "LiveScreenTranslatorSetup/1.0";

                using (var resp = (HttpWebResponse)req.GetResponse())
                using (var stream = resp.GetResponseStream())
                using (var dst = new FileStream(tmp, FileMode.Create, FileAccess.Write, FileShare.None))
                {
                    if (resp.ContentLength > 0 && fname == "model.bin")
                    {
                        estimatedTotal = downloadedAll + resp.ContentLength;
                    }
                    byte[] buf = new byte[1024 * 256];
                    int read;
                    DateTime lastUi = DateTime.MinValue;
                    while ((read = stream.Read(buf, 0, buf.Length)) > 0)
                    {
                        dst.Write(buf, 0, read);
                        downloadedAll += read;
                        if ((DateTime.Now - lastUi).TotalMilliseconds > 120)
                        {
                            lastUi = DateTime.Now;
                            int pct = 42 + (int)((downloadedAll * 48) / Math.Max(1, estimatedTotal));
                            pct = Math.Min(90, Math.Max(42, pct));
                            double mbDone = downloadedAll / (1024.0 * 1024.0);
                            double mbTot = estimatedTotal / (1024.0 * 1024.0);
                            UpdateProgress(
                                pct,
                                "מוריד את מודל התרגום המקומי (חד-פעמי)...",
                                string.Format("מוריד {0}: {1:F1} MB מתוך {2:F0} MB", fname, mbDone, mbTot)
                            );
                        }
                    }
                }
                if (File.Exists(target)) File.Delete(target);
                File.Move(tmp, target);
            }
        }

        private static void CreateShortcut(string shortcutPath, string targetPath, string arguments, string workDir, string iconPath, string description)
        {
            try
            {
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType == null) return;
                dynamic shell = Activator.CreateInstance(shellType);
                dynamic shortcut = shell.CreateShortcut(shortcutPath);
                shortcut.TargetPath = targetPath;
                shortcut.Arguments = arguments;
                shortcut.WorkingDirectory = workDir;
                if (File.Exists(iconPath)) shortcut.IconLocation = iconPath + ",0";
                shortcut.Description = description;
                shortcut.Save();
            }
            catch { }
        }

        public void RunLayoutTest(string outDir)
        {
            Directory.CreateDirectory(outDir);
            for (int step = 1; step <= 4; step++)
            {
                ShowStep(step);
                if (step == 3)
                {
                    UpdateProgress(64, "פורס קובצי תוכנה ומודל אופליין...", "מעתיק: models/nllb-200-600m-int8/model.bin");
                }
                Application.DoEvents();
                Thread.Sleep(150);
                using (var bmp = new Bitmap(Width, Height))
                {
                    DrawToBitmap(bmp, new Rectangle(0, 0, Width, Height));
                    bmp.Save(Path.Combine(outDir, "wizard-step-" + step + ".png"), ImageFormat.Png);
                }
            }
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            if (_gifBox != null) _gifBox.Image = null;
            if (_gifImage != null) _gifImage.Dispose();
            base.OnFormClosed(e);
        }
    }
}
