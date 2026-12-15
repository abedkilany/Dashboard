using System.ComponentModel;
using System.Net;
using System.Net.Sockets;
using System.Security.Authentication;
using Microsoft.Data.SqlClient;

namespace SqlClientProbe;

internal sealed class ProbeForm : Form
{
    private readonly TextBox _server = new() { Text = "localhost" };
    private readonly NumericUpDown _port = new() { Minimum = 1, Maximum = 65535, Value = 1433 };
    private readonly TextBox _database = new();
    private readonly TextBox _username = new();
    private readonly TextBox _password = new() { UseSystemPasswordChar = true };
    private readonly NumericUpDown _timeout = new() { Minimum = 5, Maximum = 60, Value = 15 };
    private readonly ComboBox _encryption = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly TextBox _expectedCertificateName = new();
    private readonly Button _connect = new() { Text = "Connect and run safe probe" };
    private readonly Label _result = new() { AutoSize = true, MaximumSize = new Size(540, 0) };
    private bool _isWorking;

    public ProbeForm()
    {
        Text = "Microsoft SqlClient connection probe";
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = true;
        ClientSize = new Size(600, 530);

        _encryption.Items.AddRange(["Required (validate certificate)", "Optional (local synthetic test only)"]);
        _encryption.SelectedIndex = 0;

        var table = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            Padding = new Padding(18),
            ColumnCount = 2,
            RowCount = 11,
            AutoSize = false
        };
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 190));
        table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));

        AddRow(table, 0, "Server host", _server);
        AddRow(table, 1, "Port", _port);
        AddRow(table, 2, "Database", _database);
        AddRow(table, 3, "SQL username", _username);
        AddRow(table, 4, "SQL password", _password);
        AddRow(table, 5, "Connection timeout (seconds)", _timeout);
        AddRow(table, 6, "Encryption", _encryption);
        AddRow(table, 7, "Expected certificate name (advanced)", _expectedCertificateName);

        var warning = new Label
        {
            AutoSize = true,
            MaximumSize = new Size(540, 0),
            Text = "Optional encryption can send application data without encryption. It is restricted to loopback hosts and requires a separate confirmation for synthetic, non-production use. Never enter customer data or credentials in Optional mode."
        };
        table.Controls.Add(warning, 0, 8);
        table.SetColumnSpan(warning, 2);

        _connect.AutoSize = true;
        _connect.Click += async (_, _) => await ConnectAsync();
        table.Controls.Add(_connect, 1, 9);
        table.Controls.Add(_result, 0, 10);
        table.SetColumnSpan(_result, 2);
        Controls.Add(table);

        AcceptButton = _connect;
        FormClosing += (_, eventArgs) =>
        {
            if (_isWorking)
            {
                eventArgs.Cancel = true;
                return;
            }

            _password.Clear();
        };
    }

    private static void AddRow(TableLayoutPanel table, int row, string label, Control control)
    {
        table.RowStyles.Add(new RowStyle(SizeType.Absolute, 38));
        table.Controls.Add(new Label { Text = label, AutoSize = true, Anchor = AnchorStyles.Left }, 0, row);
        control.Dock = DockStyle.Fill;
        table.Controls.Add(control, 1, row);
    }

    private async Task ConnectAsync()
    {
        _isWorking = true;
        _connect.Enabled = false;
        _result.Text = "Connecting…";
        try
        {
            var optional = _encryption.SelectedIndex == 1;
            if (optional)
            {
                if (!string.IsNullOrWhiteSpace(_expectedCertificateName.Text))
                {
                    ShowResult("CERTIFICATE_NAME_REQUIRES_REQUIRED_MODE", "Clear the expected certificate name or select Required encryption.");
                    return;
                }

                if (!IsLoopbackHost(_server.Text.Trim()))
                {
                    ShowResult("OPTIONAL_REQUIRES_LOCAL_HOST", "Optional encryption is allowed only for a loopback host such as localhost or 127.0.0.1.");
                    return;
                }

                var confirmed = MessageBox.Show(
                    "Confirm that this loopback endpoint is a synthetic, non-production test system and that you are not sending customer credentials or data. Optional encryption may leave application data unencrypted. Continue?",
                    "Confirm local synthetic test",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Warning,
                    MessageBoxDefaultButton.Button2);
                if (confirmed != DialogResult.Yes)
                {
                    ShowResult("OPTIONAL_CANCELLED", "No connection was attempted.");
                    return;
                }
            }

            var builder = new SqlConnectionStringBuilder
            {
                DataSource = $"{_server.Text.Trim()},{_port.Value}",
                InitialCatalog = _database.Text.Trim(),
                UserID = _username.Text,
                Password = _password.Text,
                IntegratedSecurity = false,
                PersistSecurityInfo = false,
                Pooling = false,
                ConnectTimeout = decimal.ToInt32(_timeout.Value),
                Encrypt = optional ? SqlConnectionEncryptOption.Optional : SqlConnectionEncryptOption.Mandatory,
                TrustServerCertificate = false
            };
            if (!string.IsNullOrWhiteSpace(_expectedCertificateName.Text))
            {
                builder.HostNameInCertificate = _expectedCertificateName.Text.Trim();
            }

            await using var connection = new SqlConnection(builder.ConnectionString);
            await connection.OpenAsync();
            await using var command = connection.CreateCommand();
            command.CommandText = "SELECT CAST(1 AS int)";
            command.CommandTimeout = 5;
            var value = await command.ExecuteScalarAsync();
            await connection.CloseAsync();
            var probePassed = value is int result && result == 1;
            ShowResult(probePassed ? "PROBE_OK" : "PROBE_UNEXPECTED_RESULT", probePassed
                ? $"Connection succeeded. The fixed read-only probe returned 1. Encryption requested: {(optional ? "Optional" : "Required")}. Negotiated encryption was not independently measured."
                : "The fixed probe returned an unexpected result.");
        }
        catch (Exception exception)
        {
            ShowResult(Classify(exception), "Connection or probe failed. Raw provider details were suppressed.");
        }
        finally
        {
            _isWorking = false;
            _connect.Enabled = true;
        }
    }

    private void ShowResult(string code, string message) => _result.Text = $"{code}: {message}";

    private static bool IsLoopbackHost(string host) =>
        string.Equals(host, "localhost", StringComparison.OrdinalIgnoreCase) ||
        (IPAddress.TryParse(host, out var address) && IPAddress.IsLoopback(address));

    private static string Classify(Exception exception)
    {
        for (Exception? current = exception; current is not null; current = current.InnerException)
        {
            if (current is SqlException sql)
            {
                if (sql.Number == 18456) return "LOGIN_FAILED";
                if (sql.Number == -2) return "TIMEOUT";
            }

            if (current is Win32Exception win32)
            {
                switch (unchecked((uint)win32.NativeErrorCode))
                {
                    case 0x800B0109: return "TLS_CERT_UNTRUSTED_ROOT";
                    case 0x800B010F: return "TLS_CERT_NAME_MISMATCH";
                    case 0x800B0101: return "TLS_CERT_EXPIRED";
                }
            }

            if (current is AuthenticationException) return "TLS_HANDSHAKE_FAILED";
            if (current is SocketException socket)
            {
                return socket.SocketErrorCode switch
                {
                    SocketError.ConnectionRefused => "ENDPOINT_REFUSED",
                    SocketError.HostNotFound or SocketError.NoData or SocketError.TryAgain => "NAME_RESOLUTION_FAILED",
                    SocketError.TimedOut => "TIMEOUT",
                    SocketError.NetworkUnreachable or SocketError.HostUnreachable => "NETWORK_UNREACHABLE",
                    _ => "UNKNOWN"
                };
            }
        }

        return "UNKNOWN";
    }
}
