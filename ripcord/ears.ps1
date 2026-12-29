# Listens for box.py. "go" on its input opens the microphone for one order, "stop" closes it. It prints "part <words so far>" while the user talks, then "done <the order>" or "none <why>".
# This is Windows' own speech recognition: the microphone is only open between "go" and the answer, and Microsoft turns the sound into text.
$c = New-Object CodeDom.Compiler.CompilerParameters; $c.GenerateInMemory = $true
foreach ($a in 'System', 'System.Core', 'System.Runtime.WindowsRuntime', 'System.Runtime', 'System.Runtime.InteropServices.WindowsRuntime') { [void]$c.ReferencedAssemblies.Add([Reflection.Assembly]::LoadWithPartialName($a).Location) }
$c.CompilerOptions = (('Foundation', 'Media', 'Globalization', 'Storage' | % { "/r:`"$env:SystemRoot\System32\WinMetadata\Windows.$_.winmd`"" }) -join ' ') + ' /optimize /nowarn:1701,1702'
Add-Type -CompilerParameters $c -TypeDefinition @'
using System; using System.Text; using System.Threading; using Windows.Foundation; using Windows.Media.SpeechRecognition;
public static class Ears {
  static readonly object one = new object(); static void Out(string s) { lock (one) Console.WriteLine(s.Replace("\n", " ").Replace("\r", " ")); }
  static void Wait(IAsyncInfo a) { while (a.Status == AsyncStatus.Started) Thread.Sleep(15); if (a.Status == AsyncStatus.Error) throw a.ErrorCode; }
  static SpeechRecognizer ear; static volatile bool open;
  static void Listen() {
    try {
      if (ear == null) { var e = new SpeechRecognizer(); e.Timeouts.InitialSilenceTimeout = TimeSpan.FromSeconds(6); e.Timeouts.EndSilenceTimeout = TimeSpan.FromSeconds(0.8); var c = e.CompileConstraintsAsync(); Wait(c);
        e.HypothesisGenerated += delegate(SpeechRecognizer s, SpeechRecognitionHypothesisGeneratedEventArgs a) { if (open) Out("part " + a.Hypothesis.Text); }; ear = e; }
      Out("open"); var r = ear.RecognizeAsync(); Wait(r); var got = r.GetResults(); if (!open) return;
      if (got.Status == SpeechRecognitionResultStatus.Success && got.Text != "") Out("done " + got.Text);
      else Out("none " + (got.Status == SpeechRecognitionResultStatus.MicrophoneUnavailable ? "I can\u2019t use the microphone." : "I didn\u2019t hear anything."));
    } catch (Exception x) { ear = null; Out("none " + ((uint)x.HResult == 0x80045509 ? "setting" : "Listening failed.")); }
    finally { open = false; }
  }
  public static void Run() { Console.OutputEncoding = new UTF8Encoding(false); string l;
    while ((l = Console.ReadLine()) != null) { l = l.Trim('\uFEFF', ' '); if (l == "go" && !open) { open = true; var t = new Thread(Listen); t.IsBackground = true; t.Start(); } else if (l == "stop" && open) { open = false; try { Wait(ear.StopRecognitionAsync()); } catch { } } } }
}
'@
[Ears]::Run()
