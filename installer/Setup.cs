using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Flint Proxy Manager Setup")]
[assembly: AssemblyProduct("Flint Proxy Manager")]
[assembly: AssemblyVersion("1.0.7.0")]

internal static class Setup
{
    const string Name = "Flint Proxy Manager";
    const string Version = "1.0.7";
    const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\FlintProxyManager";
#if UNINSTALLER
    const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run";
#endif

    static string InstallPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", Name);
    static string MenuPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.Programs), Name + ".lnk");
    static string AppPath = Path.Combine(InstallPath, "flint-proxy-manager.exe");
    static string Uninstaller = Path.Combine(InstallPath, "uninstall.exe");

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        try
        {
#if UNINSTALLER
            if (MessageBox.Show("Remove Flint Proxy Manager from this Windows account?", Name,
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                return;
            File.Delete(AppPath);
            File.Delete(MenuPath);
            using (var startup = Registry.CurrentUser.OpenSubKey(RunKey, true))
            {
                string command = startup == null ? null : startup.GetValue("FlintProxyManager") as string;
                if (command != null && command.Equals("\"" + AppPath + "\" --startup", StringComparison.OrdinalIgnoreCase))
                    startup.DeleteValue("FlintProxyManager", false);
            }
            Registry.CurrentUser.DeleteSubKeyTree(UninstallKey, false);
            var exitCleanup = new ProcessStartInfo(
                Path.Combine(Environment.SystemDirectory, "cmd.exe"),
                "/d /q /v:off /c ping -n 3 127.0.0.1 >nul & del /f /q \"%FLINT_UNINSTALL_FILE%\" & rmdir \"%FLINT_INSTALL_FOLDER%\"");
            exitCleanup.EnvironmentVariables["FLINT_UNINSTALL_FILE"] = Uninstaller;
            exitCleanup.EnvironmentVariables["FLINT_INSTALL_FOLDER"] = InstallPath;
            exitCleanup.UseShellExecute = false;
            exitCleanup.CreateNoWindow = true;
            Process.Start(exitCleanup);
            MessageBox.Show("Flint Proxy Manager was removed. Your saved settings are kept.", Name);
#else
            if (MessageBox.Show("Install Flint Proxy Manager " + Version + " for this Windows account?\n\n"
                    + "If Flint Proxy Manager is running, exit it from the notification area first.",
                    Name, MessageBoxButtons.OKCancel, MessageBoxIcon.Information) != DialogResult.OK)
                return;
            Directory.CreateDirectory(InstallPath);
            Extract("flint-app", AppPath);
            Extract("flint-uninstall", Uninstaller);
            CreateShortcut();
            using (var key = Registry.CurrentUser.CreateSubKey(UninstallKey))
            {
                key.SetValue("DisplayName", Name);
                key.SetValue("DisplayVersion", Version);
                key.SetValue("Publisher", "hitoriaoyama");
                key.SetValue("InstallLocation", InstallPath);
                key.SetValue("DisplayIcon", AppPath);
                key.SetValue("UninstallString", "\"" + Uninstaller + "\"");
                key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
            if (MessageBox.Show("Installation complete. Open Flint Proxy Manager now?", Name,
                    MessageBoxButtons.YesNo, MessageBoxIcon.Information) == DialogResult.Yes)
                Process.Start(AppPath);
#endif
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, Name, MessageBoxButtons.OK, MessageBoxIcon.Error);
            Environment.ExitCode = 1;
        }
    }

    static void Extract(string resource, string target)
    {
        string temporary = target + "." + Guid.NewGuid().ToString("N") + ".new";
        try
        {
            using (Stream input = Assembly.GetExecutingAssembly().GetManifestResourceStream(resource))
            using (var output = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write))
                input.CopyTo(output);
            if (File.Exists(target))
                File.Replace(temporary, target, null);
            else
                File.Move(temporary, target);
        }
        finally
        {
            File.Delete(temporary);
        }
    }

    static void CreateShortcut()
    {
        Type shellType = Type.GetTypeFromProgID("WScript.Shell");
        object shell = Activator.CreateInstance(shellType);
        object shortcut = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell,
            new object[] { MenuPath });
        Type link = shortcut.GetType();
        link.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut, new object[] { AppPath });
        link.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut, new object[] { InstallPath });
        link.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, new object[0]);
    }
}
