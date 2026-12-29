# Stays running for engine.py: reads a window's controls as text (no screenshots), presses them without the mouse, and draws Ripcord's own glowing cursor (Ghost). One JSON line in, one out.
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, WindowsBase, System.Web.Extensions, System.Drawing, System.Windows.Forms
$c = New-Object CodeDom.Compiler.CompilerParameters; $c.GenerateInMemory = $true
foreach ($a in 'System', 'System.Core', 'UIAutomationClient', 'UIAutomationTypes', 'WindowsBase', 'System.Web.Extensions', 'System.Drawing', 'System.Windows.Forms', 'System.Runtime.WindowsRuntime', 'System.Runtime', 'System.Runtime.InteropServices.WindowsRuntime') { [void]$c.ReferencedAssemblies.Add([Reflection.Assembly]::LoadWithPartialName($a).Location) }
$c.CompilerOptions = (('Foundation', 'Media', 'Graphics', 'Storage', 'Globalization' | % { "/r:`"$env:SystemRoot\System32\WinMetadata\Windows.$_.winmd`"" }) -join ' ') + ' /optimize /nowarn:1701,1702'
Add-Type -CompilerParameters $c -TypeDefinition @'
using System; using System.Collections.Generic; using System.Diagnostics; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Windows.Automation; using System.Web.Script.Serialization; using System.Drawing; using System.Drawing.Drawing2D; using System.Drawing.Imaging;
// Ripcord's cursor: a picture on top of everything that clicks pass straight through. Its edge glows: beating while it thinks, steady while it acts.
public class Ghost : System.Windows.Forms.Form {
  [StructLayout(LayoutKind.Sequential)] struct Pt { public int X, Y; public Pt(int x, int y) { X = x; Y = y; } }
  [StructLayout(LayoutKind.Sequential, Pack = 1)] struct Blend { public byte Op, Flags, Alpha, Format; }
  [DllImport("user32.dll")] static extern bool UpdateLayeredWindow(IntPtr h, IntPtr dst, ref Pt pos, ref Pt size, IntPtr src, ref Pt from, int key, ref Blend b, int flags);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int t, uint f);
  [DllImport("user32.dll")] static extern IntPtr GetDC(IntPtr h); [DllImport("user32.dll")] static extern int ReleaseDC(IntPtr h, IntPtr d);
  [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr d); [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr d);
  [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr d, IntPtr o); [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr o);
  static Bitmap glass, halo, shine; static byte[] lens; static bool live; static float K = 1; static int Dot, W, H, CX, CY; // sizes follow the screen's scaling
  public static volatile string State = "off", Label = ""; public static volatile int TX, TY;
  static int since; double x, y, r = 255, g = 122, b = 40, alpha; string was = "off"; bool up; static readonly Dictionary<string, Color> Colours = new Dictionary<string, Color> {
    { "think", Color.FromArgb(255, 122, 40) }, { "open", Color.FromArgb(255, 122, 40) }, { "click", Color.FromArgb(255, 122, 40) }, { "type", Color.FromArgb(255, 122, 40) },
    { "wait", Color.FromArgb(255, 190, 50) }, { "done", Color.FromArgb(70, 200, 120) }, { "stop", Color.FromArgb(240, 60, 60) } };
  public static void Mark(string s, string l) { if (s != State) since = Environment.TickCount; State = s; Label = l ?? ""; }
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override System.Windows.Forms.CreateParams CreateParams { get { var c = base.CreateParams; c.ExStyle |= 0x80000 | 0x20 | 0x08000000 | 0x80 | 0x8; return c; } }
  public Ghost() { FormBorderStyle = System.Windows.Forms.FormBorderStyle.None; ShowInTaskbar = false; StartPosition = System.Windows.Forms.FormStartPosition.Manual; Location = new Point(-2000, -2000); Size = new Size(W, H);
    var t = new System.Windows.Forms.Timer { Interval = 16 }; t.Tick += delegate { try { Frame(); } catch { } }; t.Start(); }
  [DllImport("user32.dll")] static extern bool SetWindowDisplayAffinity(IntPtr h, uint a);
  protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); live = SetWindowDisplayAffinity(Handle, 0x11); } // left out of what it reads, or it would see itself; older Windows gets the plain glass picture
  static byte[] Bytes(Bitmap b) { var d = b.LockBits(new Rectangle(0, 0, b.Width, b.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb); var o = new byte[d.Stride * b.Height]; Marshal.Copy(d.Scan0, o, 0, o.Length); b.UnlockBits(d); return o; }
  // Liquid glass: takes the small square under the cursor, bends it by the lens map and tints it. It is redrawn every frame, in memory only, and never kept or sent.
  static Bitmap Bend(int left, int top) {
    int n = Dot, pad = n / 8 + 2, m = n + 2 * pad; byte[] a; using (var under = new Bitmap(m, m, PixelFormat.Format32bppArgb)) { using (var g = Graphics.FromImage(under)) g.CopyFromScreen(left - pad, top - pad, 0, 0, new Size(m, m)); a = Bytes(under); }
    var o = new byte[n * n * 4]; for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { int q = (j * n + i) * 4, w = lens[q]; if (w == 0) continue; // the map is kept as blue, green, red
        double dx = (lens[q + 2] - 128) / 127.0, dy = (lens[q + 1] - 128) / 127.0, k = 0.20 + 0.34 * Math.Min(1, Math.Sqrt(dx * dx + dy * dy));
        for (int c = 0; c < 3; c++) { double f = n * (0.105 - 0.01 * c), px = i + pad + dx * f, py = j + pad + dy * f; int ix = (int)px, iy = (int)py; double fx = px - ix, fy = py - iy; int s = (iy * m + ix) * 4 + c;
          double v = (a[s] * (1 - fx) + a[s + 4] * fx) * (1 - fy) + (a[s + m * 4] * (1 - fx) + a[s + m * 4 + 4] * fx) * fy; o[q + c] = (byte)(v * (1 - k) + (c == 0 ? 60 : c == 1 ? 138 : 255) * k); }
        o[q + 3] = (byte)w; }
    var r = new Bitmap(n, n, PixelFormat.Format32bppArgb); var l = r.LockBits(new Rectangle(0, 0, n, n), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb); Marshal.Copy(o, 0, l.Scan0, o.Length); r.UnlockBits(l); return r; }
  void Frame() {
    var s = State; int age = Environment.TickCount - since; if ((s == "done" && age > 1300) || (s == "stop" && age > 1800)) State = s = "off";
    alpha += ((s == "off" ? 0 : 1) - alpha) * 0.2; if (s == "off" && alpha < 0.03) { if (up) { up = false; SetWindowPos(Handle, IntPtr.Zero, -2000, -2000, 0, 0, 0x15); } was = "off"; return; }
    if (was == "off" && !up) { x = TX; y = TY; } was = s; x += (TX - x) * 0.24; y += (TY - y) * 0.24;
    if (Colours.ContainsKey(s)) { var c = Colours[s]; r += (c.R - r) * 0.2; g += (c.G - g) * 0.2; b += (c.B - b) * 0.2; }
    var col = Color.FromArgb((int)r, (int)g, (int)b); double time = Environment.TickCount / 1000.0; // the edge glow beats while it thinks or waits, and is steady while it acts
    float glow = s == "think" ? (float)(0.62 + 0.38 * Math.Sin(time * 5)) : s == "wait" ? (float)(0.65 + 0.35 * Math.Sin(time * 3)) : 1f;
    using (var bmp = new Bitmap(W, H, PixelFormat.Format32bppPArgb)) { using (var gr = Graphics.FromImage(bmp)) { gr.SmoothingMode = SmoothingMode.AntiAlias; gr.InterpolationMode = InterpolationMode.HighQualityBicubic; gr.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        var spot = new Rectangle(CX - (int)(Dot * 70 / 480f), CY - (int)(Dot * 62 / 480f), Dot, Dot);
        using (var ia = new ImageAttributes()) { var m = new ColorMatrix { Matrix00 = 0, Matrix11 = 0, Matrix22 = 0, Matrix33 = glow, Matrix40 = col.R / 255f, Matrix41 = col.G / 255f, Matrix42 = col.B / 255f }; ia.SetColorMatrix(m); gr.DrawImage(halo, spot, 0, 0, halo.Width, halo.Height, GraphicsUnit.Pixel, ia); }
        Bitmap bent = null; if (live) try { bent = Bend((int)x - CX + spot.X, (int)y - CY + spot.Y); } catch { }
        if (bent != null) { using (bent) gr.DrawImage(bent, spot); gr.DrawImage(shine, spot); } else gr.DrawImage(glass, spot);
        var l = Label; if (l.Length > 28) l = l.Substring(0, 27) + "\u2026"; if (l != "") using (var f = new Font("Segoe UI Semibold", 12.5f * K, FontStyle.Regular, GraphicsUnit.Pixel)) { var z = gr.MeasureString(l, f); float lx = CX + 40 * K, ly = CY + 48 * K, lw = z.Width + 14 * K, lh = 23 * K;
          using (var pill = new GraphicsPath()) { pill.AddArc(lx, ly, lh, lh, 90, 180); pill.AddArc(lx + lw - lh, ly, lh, lh, 270, 180); pill.CloseFigure(); using (var cream = new SolidBrush(Color.FromArgb(245, 250, 249, 245))) gr.FillPath(cream, pill); using (var pen = new Pen(Color.FromArgb(150, col), 1.2f * K)) gr.DrawPath(pen, pill); } using (var ink = new SolidBrush(Color.FromArgb(61, 57, 41))) gr.DrawString(l, f, ink, lx + 7 * K, ly + 3 * K); } }
      IntPtr screen = GetDC(IntPtr.Zero), mem = CreateCompatibleDC(screen), hb = bmp.GetHbitmap(Color.FromArgb(0)), old = SelectObject(mem, hb);
      var pos = new Pt((int)x - CX, (int)y - CY); var size = new Pt(W, H); var from = new Pt(0, 0); var bl = new Blend { Alpha = (byte)(255 * Math.Min(1, alpha)), Format = 1 };
      up = true; SetWindowPos(Handle, new IntPtr(-1), 0, 0, 0, 0, 0x13); UpdateLayeredWindow(Handle, screen, ref pos, ref size, mem, ref from, 0, ref bl, 2);
      SelectObject(mem, old); DeleteObject(hb); DeleteDC(mem); ReleaseDC(IntPtr.Zero, screen); }
  }
  public static void Start(string folder) { using (var gr = Graphics.FromHwnd(IntPtr.Zero)) K = gr.DpiX / 96f; Dot = (int)(76 * K); W = (int)(330 * K); H = (int)(130 * K); CX = CY = (int)(28 * K);
    glass = new Bitmap(new System.IO.MemoryStream(System.IO.File.ReadAllBytes(System.IO.Path.Combine(folder, "cursor.png")))); halo = new Bitmap(new System.IO.MemoryStream(System.IO.File.ReadAllBytes(System.IO.Path.Combine(folder, "glow.png")))); shine = new Bitmap(new System.IO.MemoryStream(System.IO.File.ReadAllBytes(System.IO.Path.Combine(folder, "shine.png"))));
    using (var map = new Bitmap(new System.IO.MemoryStream(System.IO.File.ReadAllBytes(System.IO.Path.Combine(folder, "lens.png"))))) using (var fit = new Bitmap(Dot, Dot, PixelFormat.Format32bppArgb)) { using (var gr = Graphics.FromImage(fit)) { gr.InterpolationMode = InterpolationMode.HighQualityBicubic; gr.DrawImage(map, 0, 0, Dot, Dot); } lens = Bytes(fit); } var t = new Thread(delegate() { System.Windows.Forms.Application.Run(new Ghost()); }); t.SetApartmentState(ApartmentState.STA); t.IsBackground = true; t.Start(); }
}
public static class Clicker {
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] static extern bool GetCursorPos(out P p);
  [DllImport("user32.dll")] static extern void mouse_event(uint f, int x, int y, int d, IntPtr e);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(P p); [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, uint f); [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out R r);
  struct P { public int X, Y; } struct R { public int L, T, Ri, B; }
  class Item { public string Kind, Name, Value, Alt = ""; public System.Windows.Rect Box; public bool Secret; public AutomationElement E; }
  static List<Item> items = new List<Item>(); static string title = "", proc = ""; static IntPtr win; static AutomationElement field;
  static readonly HashSet<string> Kinds = new HashSet<string>("Button Hyperlink MenuItem TabItem ListItem CheckBox RadioButton Edit ComboBox TreeItem SplitButton DataItem Document Slider Text Image".Split(' '));
  static string KindOf(AutomationElement e) { var c = e.Cached.ControlType; return c == null ? "" : c.ProgrammaticName.Replace("ControlType.", ""); } // some parts of File Explorer have no type
  static void Walk(AutomationElement e, List<AutomationElement> l) { if (!e.Cached.IsOffscreen && Kinds.Contains(KindOf(e))) l.Add(e); foreach (AutomationElement c in e.CachedChildren) Walk(c, l); }
  static void Read(int max, IntPtr want) {
    items.Clear(); win = want == IntPtr.Zero ? GetForegroundWindow() : want; title = proc = ""; if (win == IntPtr.Zero) return; var sb = new StringBuilder(300); GetWindowText(win, sb, 300); title = sb.ToString();
    uint pid; GetWindowThreadProcessId(win, out pid); try { proc = Process.GetProcessById((int)pid).ProcessName.ToLower(); } catch { proc = ""; }
    if (Regex.IsMatch(proc, "^(claude|windowsterminal|powershell|cmd|regedit)$")) return; // never operated, so not read
    var q = new CacheRequest(); foreach (var a in new[] { AutomationElement.NameProperty, AutomationElement.BoundingRectangleProperty, AutomationElement.IsPasswordProperty, AutomationElement.ControlTypeProperty, AutomationElement.IsOffscreenProperty }) q.Add(a);
    q.Add(ValuePattern.ValueProperty); q.TreeScope = TreeScope.Subtree; q.TreeFilter = Automation.ControlViewCondition; // the whole window in one go, which is what makes it quick
    var all = new List<AutomationElement>(); if (proc == "steamwebhelper") { // slow to answer: go level by level and stop after 1.2 s with what there is, as its words are read too
      q.TreeScope = TreeScope.Element | TreeScope.Children; var clock = Stopwatch.StartNew(); var todo = new Queue<AutomationElement>(); todo.Enqueue(AutomationElement.FromHandle(win));
      while (todo.Count > 0 && clock.ElapsedMilliseconds < 1200 && all.Count < 260) { try { foreach (AutomationElement c in todo.Dequeue().GetUpdatedCache(q).CachedChildren) { if (c.Cached.IsOffscreen) continue; if (Kinds.Contains(KindOf(c))) all.Add(c); todo.Enqueue(c); } } catch (ElementNotAvailableException) { } }
    } else Walk(AutomationElement.FromHandle(win).GetUpdatedCache(q), all);
    var seen = new HashSet<string>(); int texts = 0;
    foreach (AutomationElement e in all) {
      var k = KindOf(e); var n = Regex.Replace(e.Cached.Name ?? "", @"\s+", " ").Trim(); var b = e.Cached.BoundingRectangle;
      if (b.IsEmpty || b.Width < 3 || b.Height < 3) continue; bool field = k == "Edit" || k == "ComboBox" || k == "Document";
      if (n == "" && !field) continue; if ((k == "Text" || k == "Image") && (n.Length < 2 || !seen.Add(n) || ++texts > (max > 300 ? 900 : 70))) continue; seen.Add(n);
      string v = ""; if (field && !e.Cached.IsPassword) { var o = e.GetCachedPropertyValue(ValuePattern.ValueProperty) as string; if (o != null) v = o.Length > 60 ? o.Substring(0, 60) : o; }
      items.Add(new Item { Kind = k, Name = n.Length > 80 ? n.Substring(0, 80) : n, Value = v, Box = b, Secret = e.Cached.IsPassword, E = e }); if (items.Count >= max) break;
    }
  }
  static readonly Regex Risky = new Regex(@"\b(send|submit|post|publish|delete|remove|erase|format|uninstall|buy|pay|order|checkout|purchase|subscribe|confirm|allow|approve|accept|agree|authori[sz]e|sign (in|out|up)|log ?(in|out)|transfer|donate|shut ?down|restart|reset|install|move to (bin|trash)|empty)\b|add to (cart|basket)", RegexOptions.IgnoreCase);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  static R at; // where the window was when its words were read
  // For apps that keep their buttons to themselves: Windows' own text reader finds the words in a picture of the window. The picture stays in memory and is dropped at once; only the words are used.
  static void Eyes() {
    if (win == IntPtr.Zero || proc == "" || Regex.IsMatch(proc, "^(claude|windowsterminal|powershell|cmd|regedit)$")) return; if (!GetWindowRect(win, out at)) return; int w = at.Ri - at.L, h = at.B - at.T; if (w < 40 || h < 40) return;
    var reader = Windows.Media.Ocr.OcrEngine.TryCreateFromUserProfileLanguages(); if (reader == null) return; 
    using (var shot = new Bitmap(w, h, PixelFormat.Format32bppArgb)) { using (var g = Graphics.FromImage(shot)) { var dc = g.GetHdc(); PrintWindow(win, dc, 2); g.ReleaseHdc(dc); }
      double zoom = Math.Min(w < 1500 ? 2 : 1.5, 9000.0 / Math.Max(w, h)); foreach (var plain in new[] { false, true }) Words(reader, shot, w, h, zoom, plain); } // once in pure black and white, which finds light words on coloured buttons, and once as it is
  }
  static void Words(Windows.Media.Ocr.OcrEngine reader, Bitmap shot, int w, int h, double zoom, bool plain) { int zw = (int)(w * zoom), zh = (int)(h * zoom); byte[] px;
      using (var big = new Bitmap(zw, zh, PixelFormat.Format32bppArgb)) { using (var g = Graphics.FromImage(big)) { g.InterpolationMode = InterpolationMode.HighQualityBilinear; g.DrawImage(shot, 0, 0, zw, zh); } var d = big.LockBits(new Rectangle(0, 0, zw, zh), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb); px = new byte[d.Stride * zh]; Marshal.Copy(d.Scan0, px, 0, px.Length); big.UnlockBits(d); }
    if (!plain) for (int k = 0; k < px.Length; k += 4) { byte v = px[k] * 29 + px[k + 1] * 150 + px[k + 2] * 77 > 165 * 256 ? (byte)0 : (byte)255; px[k] = px[k + 1] = px[k + 2] = v; }
    var pen = new Windows.Storage.Streams.DataWriter(); pen.WriteBytes(px); using (var soft = Windows.Graphics.Imaging.SoftwareBitmap.CreateCopyFromBuffer(pen.DetachBuffer(), Windows.Graphics.Imaging.BitmapPixelFormat.Bgra8, zw, zh, Windows.Graphics.Imaging.BitmapAlphaMode.Ignore)) {
      var job = reader.RecognizeAsync(soft); for (int k = 0; k < 400 && job.Status == Windows.Foundation.AsyncStatus.Started; k++) Thread.Sleep(10); if (job.Status != Windows.Foundation.AsyncStatus.Completed) return;
      foreach (var line in job.GetResults().Lines) { // words far apart on one line are separate buttons
        string t = ""; double l = 0, top = 0, r = 0, b = 0; foreach (var word in line.Words) { var q = word.BoundingRect; if (t != "" && q.X - r > q.Height * 1.1) { Seen(t, l, top, r, b, zoom); t = ""; }
          if (t == "") { t = word.Text; l = q.X; top = q.Y; r = q.X + q.Width; b = q.Y + q.Height; } else { t += " " + word.Text; top = Math.Min(top, q.Y); r = q.X + q.Width; b = Math.Max(b, q.Y + q.Height); } }
        if (t != "") Seen(t, l, top, r, b, zoom); } }
  }
  static void Seen(string t, double l, double top, double r, double b, double zoom) {
    if (t.Length < 2 || items.Count >= 330) return; var box = new System.Windows.Rect(at.L + l / zoom, at.T + top / zoom, (r - l) / zoom, (b - top) / zoom); double x = box.X + box.Width / 2, y = box.Y + box.Height / 2;
    foreach (var e in items) if (e.E != null && Simple(e.Name).Contains(Simple(t)) && e.Box.Contains(x, y)) return; // already known as a real control
    foreach (var e in items) if (e.E == null && Math.Max(e.Box.Height, box.Height) < 1.7 * Math.Min(e.Box.Height, box.Height) && (e.Box.Contains(x, y) || box.Contains(e.Box.X + e.Box.Width / 2, e.Box.Y + e.Box.Height / 2))) { e.Alt += " " + t; return; } // read twice: both readings count when deciding what is risky
    items.Add(new Item { Kind = "Seen", Name = t.Length > 80 ? t.Substring(0, 80) : t, Value = "", Box = box });
  }
  static object Under(P to) { // what is really there, in case the words were misread
    try { var e = AutomationElement.FromPoint(new System.Windows.Point(to.X, to.Y)); if (e.Current.IsPassword) return new { risky = "the password box" }; var kind = e.Current.ControlType.ProgrammaticName.Replace("ControlType.", ""); if (kind == "Button" || kind == "Hyperlink") return Stop(e.Current.Name ?? "", kind); } catch { } return null;
  }
  static object List() { int real = 0; var l = new List<object>(); foreach (var e in items) { l.Add(new[] { e.Kind, e.Name, e.Secret ? "(password)" : e.Value }); if (e.E != null && e.Name != "" && e.Kind != "Text" && e.Kind != "Image" && !Regex.IsMatch(e.Name, "^(minimi[sz]e|maximi[sz]e|restore|close|system)$", RegexOptions.IgnoreCase)) real++; } return new { title = title, proc = proc, items = l, thin = real < 6 || proc == "steamwebhelper" }; }
  static bool own; // the page being tested is the user's own, on this PC: its Submit and Delete may be pressed
  static readonly List<Func<string>> past = new List<Func<string>>(); static int made = -1; // how to take back what was done; each returns "" or why it could not
  static void Back(Func<string> f) { past.Add(f); made = past.Count - 1; }
  static object Stop(string name, string kind) {
    if (own) return null;
    if ((Risky.IsMatch(name) || (kind == "Seen" && Regex.IsMatch(name.Replace(" ", ""), "buynow|placeorder|checkout|signin|signup|login|logout|payment|addtocart|sendmessage", RegexOptions.IgnoreCase))) && kind != "Edit" && kind != "Document" && (kind != "Text" || name.Length < 25)) return new { risky = name }; return null;
  }
  static bool Try(AutomationElement e, string kind, int times) { // the ways a control can be told it was pressed, with no mouse
    object p; Action go = null;
    if (e.TryGetCurrentPattern(TogglePattern.Pattern, out p)) { var t = (TogglePattern)p; go = delegate { var was = t.Current.ToggleState; t.Toggle(); Back(delegate { if (t.Current.ToggleState == was) return "it has changed since"; t.Toggle(); return ""; }); }; }
    else if (kind != "ListItem" || times > 1 || proc != "explorer") { if (e.TryGetCurrentPattern(InvokePattern.Pattern, out p)) { var t = (InvokePattern)p; go = delegate { t.Invoke(); }; } }
    if (go == null && times == 1) {
      if (e.TryGetCurrentPattern(SelectionItemPattern.Pattern, out p)) { var t = (SelectionItemPattern)p; go = delegate { t.Select(); }; }
      else if (e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern, out p)) { var t = (ExpandCollapsePattern)p; go = delegate { if (t.Current.ExpandCollapseState == ExpandCollapseState.Expanded) t.Collapse(); else t.Expand(); }; }
    }
    if (go == null) return false; Exception bad = null; var th = new Thread(delegate() { try { go(); } catch (Exception x) { bad = x; } }); th.IsBackground = true; th.Start(); th.Join(1500); // a press that opens a dialog may not return
    return bad == null;
  }
  static object Press(int i, int times, bool right) {
    var e = items[i]; var no = Stop(e.Name, e.Kind); if (no != null) return no; if (e.Secret) return new { risky = "the password box" };
    if (e.E == null && Stop(e.Alt, e.Kind) != null) return new { risky = e.Name };
    if (e.E == null) { R now; if (!GetWindowRect(win, out now) || now.L != at.L || now.T != at.T || now.Ri != at.Ri) return new { error = "moved" }; Ghost.TX = (int)(e.Box.X + e.Box.Width / 2); Ghost.TY = (int)(e.Box.Y + e.Box.Height / 2); Ghost.Mark("click", (right ? "Right-clicking " : "Clicking ") + e.Name); Thread.Sleep(230); field = null; return new { found = e.Name, i = i, need = true }; }
    var box = e.Box; try { box = e.E.Current.BoundingRectangle; if (Regex.Replace(e.E.Current.Name ?? "", @"\s+", " ").Trim().StartsWith(e.Name) == false) return new { error = "changed" }; } catch { return new { error = "gone" }; }
    if (box.IsEmpty) box = e.Box; Ghost.TX = (int)(box.X + box.Width / 2); Ghost.TY = (int)(box.Y + box.Height / 2); Ghost.Mark("click", (right ? "Right-clicking " : "Clicking ") + e.Name); Thread.Sleep(230);
    field = null; if ((e.Kind == "Edit" || e.Kind == "ComboBox" || e.Kind == "Document") && !right && times == 1) { object v; if (e.E.TryGetCurrentPattern(ValuePattern.Pattern, out v) && !((ValuePattern)v).Current.IsReadOnly) { field = e.E; return new { found = e.Name, i = i }; } }
    if (!right) { if (Try(e.E, e.Kind, times)) return new { found = e.Name, i = i };
      if (e.Kind == "Text" || e.Kind == "Image") { var a = e.E; for (int k = 0; k < 3; k++) { a = TreeWalker.ControlViewWalker.GetParent(a); if (a == null) break; var kind = a.Current.ControlType.ProgrammaticName.Replace("ControlType.", ""); if (kind == "Window" || kind == "Document" || kind == "Pane") break;
          object v; if (!a.TryGetCurrentPattern(InvokePattern.Pattern, out v)) continue; no = Stop(a.Current.Name ?? "", kind); if (no != null) return no; if (Try(a, kind, times)) return new { found = e.Name, i = i }; } } }
    return new { found = e.Name, i = i, need = true };
  }
  static object Real(int i, int times, bool right) { // borrows the user's cursor for an instant, then puts it back
    var it = items[i]; var b = it.E == null ? it.Box : it.E.Current.BoundingRectangle; var to = new P { X = (int)(b.X + b.Width / 2), Y = (int)(b.Y + b.Height / 2) }; P was;
    if (GetAncestor(WindowFromPoint(to), 2) != GetAncestor(win, 2)) return new { error = "covered" }; if (it.E == null) { var no = Under(to); if (no != null) return no; }
    GetCursorPos(out was); SetCursorPos(to.X, to.Y); Thread.Sleep(12);
    for (int t = 0; t < times; t++) { mouse_event(right ? 8u : 2u, 0, 0, 0, IntPtr.Zero); mouse_event(right ? 16u : 4u, 0, 0, 0, IntPtr.Zero); if (t + 1 < times) Thread.Sleep(40); }
    Thread.Sleep(12); SetCursorPos(was.X, was.Y); return new { found = items[i].Name };
  }
  static int Pid(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return (int)p; }
  static bool Long() { // a document or note with something in it: added to, never replaced
    object v; if (field == null) return true; if (!field.TryGetCurrentPattern(ValuePattern.Pattern, out v)) return true; var t = ((ValuePattern)v).Current.Value ?? "";
    return t != "" && (field.Current.ControlType == ControlType.Document || t.Length > 200 || t.Contains("\n") || t.Contains("\r"));
  }
  static object Fill(string text) { // puts text in the box itself; false means it has to be typed
    if (field == null) return new { set = false }; try { object v; if (!field.TryGetCurrentPattern(ValuePattern.Pattern, out v) || field.Current.IsPassword) return new { set = false }; var p = (ValuePattern)v;
      if (Long()) return new { set = false }; var old = p.Current.Value ?? ""; p.SetValue(text); Back(delegate { if ((p.Current.Value ?? "") != text) return "it has changed since"; p.SetValue(old); return ""; });
      for (int k = 0; k < 14; k++) { Thread.Sleep(50); try { if (((ValuePattern)field.GetCurrentPattern(ValuePattern.Pattern)).Current.Value == text) return new { set = true }; } catch { }
        try { var f = AutomationElement.FocusedElement; object o; if (f != null && f.Current.ProcessId == Pid(win) && f.TryGetCurrentPattern(ValuePattern.Pattern, out o) && ((ValuePattern)o).Current.Value == text) { field = f; return new { set = true }; } } catch { } } // some pages swap the box for another when it is used
      return new { set = false, tried = true }; } catch { return new { set = false }; }
  }
  static object Scroll(bool up, int n) {
    var root = AutomationElement.FromHandle(win); AutomationElement best = null; double area = 0;
    foreach (AutomationElement e in root.FindAll(TreeScope.Descendants, new AndCondition(new PropertyCondition(AutomationElement.IsScrollPatternAvailableProperty, true), new PropertyCondition(ScrollPattern.VerticallyScrollableProperty, true)))) { var b = e.Current.BoundingRectangle; if (!b.IsEmpty && b.Width * b.Height > area) { area = b.Width * b.Height; best = e; } }
    if (best == null) return new { set = false }; try { var p = (ScrollPattern)best.GetCurrentPattern(ScrollPattern.Pattern); for (int k = 0; k < n; k++) p.ScrollVertical(up ? ScrollAmount.LargeDecrement : ScrollAmount.LargeIncrement); return new { set = true }; } catch { return new { set = false }; }
  }
  static string Simple(string s) { return Regex.Replace(Regex.Replace(s.ToLower(), "[^a-z0-9 ]", " "), " +", " ").Trim(); }
  public static void Run(string folder) {
    SetProcessDPIAware(); Ghost.Start(folder); var j = new JavaScriptSerializer { MaxJsonLength = 9999999 }; Console.OutputEncoding = new UTF8Encoding(false); Console.InputEncoding = new UTF8Encoding(false);
    Console.WriteLine("{\"ready\":true}"); string line;
    while ((line = Console.ReadLine()) != null) { object r; string id = "0";
      try { var m = j.Deserialize<Dictionary<string, object>>(line.TrimStart('\uFEFF')); var op = (string)m["op"]; id = m["id"].ToString();
        IntPtr h = m.ContainsKey("h") && m["h"] != null ? new IntPtr(Convert.ToInt64(m["h"])) : IntPtr.Zero; Func<string, int> n = delegate(string k) { return Convert.ToInt32(m[k]); };
        if (op == "list") { Read(m.ContainsKey("all") ? 1500 : 260, h); r = List(); }
        else if (op == "made") { r = new { undo = made }; made = -1; }
        else if (op == "undo") r = new { why = past[n("i")]() };
        else if (op == "eyes") { items.RemoveAll(delegate(Item e) { return e.E == null; }); Eyes(); r = List(); }
        else if (op == "point") { var e = items[n("i")]; Ghost.TX = (int)(e.Box.X + e.Box.Width / 2); Ghost.TY = (int)(e.Box.Y + e.Box.Height / 2); Ghost.Mark("click", (string)m["text"]); r = new { set = true }; }
        else if (op == "press") { own = m.ContainsKey("own") && (bool)m["own"]; r = Press(n("i"), n("times"), (bool)m["right"]); }
        else if (op == "real") r = Real(n("i"), n("times"), (bool)m["right"]);
        else if (op == "fill") r = Fill((string)m["text"]);
        else if (op == "focus") { if (field != null) field.SetFocus(); r = new { set = field != null, swap = field != null && !Long() }; }
        else if (op == "forget") { field = null; r = new { set = true }; }
        else if (op == "scroll") { if (h != IntPtr.Zero) win = h; r = Scroll((bool)m["up"], 1); }
        else if (op == "mark") { if (m.ContainsKey("x")) { Ghost.TX = n("x"); Ghost.TY = n("y"); } else if (m.ContainsKey("h") && Ghost.State == "off") { R b; if (GetWindowRect(h, out b) && b.L > -9000) { Ghost.TX = (b.L + b.Ri) / 2; Ghost.TY = (b.T + b.B) / 2; } else { P c; GetCursorPos(out c); Ghost.TX = c.X + 60; Ghost.TY = c.Y; } } Ghost.Mark((string)m["state"], (string)m["text"]); r = new { set = true }; }
        else { Read(2000, h); var want = Simple((string)m["text"]); int best = -1, score = 0; for (int i = 0; i < items.Count; i++) { var t = Simple(items[i].Name); int s = t == want ? 6 : t.StartsWith(want + " ") ? 4 : (" " + t + " ").Contains(" " + want + " ") ? 2 : 0; if (s > 0 && items[i].Kind != "Text") s++; if (s > score) { best = i; score = s; } }
          if (best < 0) { items.Clear(); Eyes(); for (int i = 0; i < items.Count; i++) { var t = Simple(items[i].Name); int s = t == want ? 3 : (" " + t + " ").Contains(" " + want + " ") ? 1 : 0; if (s > score) { best = i; score = s; } } }
          r = best < 0 ? new { found = "" } : Press(best, 1, false); }
      } catch (Exception x) { r = new { error = x.Message }; }
      Console.WriteLine(id + " " + j.Serialize(r)); }
  }
}
'@
[Clicker]::Run($PSScriptRoot)
