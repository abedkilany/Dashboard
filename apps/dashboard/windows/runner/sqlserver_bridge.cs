// Windows in-box .NET Framework System.Data.SqlClient. No external listener.
// One request on redirected stdin, one JSON response on stdout. Never log secrets.
using System;
using System.Collections.Generic;
using System.Data;
using System.Data.SqlClient;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Globalization;
using System.ComponentModel;
using System.Security;

internal static class DashboardSqlServerBridge {
    private const int MaxRows = 10001;
    private const int MaxResponse = 8 * 1024 * 1024;
    private const string Probe = "SELECT CAST(1 AS int) AS dashboard_connection_ok";
    private const string Databases = "SELECT TOP (@rowLimit) name FROM sys.databases WHERE state = 0 AND HAS_DBACCESS(name) = 1 ORDER BY name";
    private const string Tables = "SELECT TOP (@rowLimit) TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = @tableType ORDER BY TABLE_SCHEMA, TABLE_NAME";
    private const string Columns = "SELECT TOP (@rowLimit) COLUMN_NAME, ORDINAL_POSITION FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = @schema AND TABLE_NAME = @table ORDER BY ORDINAL_POSITION";
    private const string Identifier = @"\[(?:[^\]]|\]\]){1,256}\]";
    private static readonly Regex Preview = new Regex(@"\ASELECT TOP \(@rowLimit\) " + Identifier + "(?:, " + Identifier + "){0,15} FROM " + Identifier + @"\." + Identifier + @"\z", RegexOptions.CultureInvariant, TimeSpan.FromSeconds(1));

    private static string Str(Dictionary<string, object> request, string key) {
        return (string)request[key];
    }
    private static int Num(Dictionary<string, object> request, string key) {
        return Convert.ToInt32(request[key], CultureInfo.InvariantCulture);
    }
    private static object SafeValue(object value) {
        if (value == null || value == DBNull.Value) return null;
        if (value is byte[]) return "<binary " + ((byte[])value).Length + " bytes>";
        if (value is DateTime) return ((DateTime)value).ToString("o", CultureInfo.InvariantCulture);
        if (value is DateTimeOffset) return ((DateTimeOffset)value).ToString("o", CultureInfo.InvariantCulture);
        if (value is decimal) return ((decimal)value).ToString(CultureInfo.InvariantCulture);
        if (value is bool || value is int || value is long || value is short || value is byte) return value;
        if (value is double && !Double.IsInfinity((double)value) && !Double.IsNaN((double)value)) return value;
        if (value is float && !Single.IsInfinity((float)value) && !Single.IsNaN((float)value)) return value;
        var text = Convert.ToString(value, CultureInfo.InvariantCulture) ?? "";
        return text.Length > 4096 ? text.Substring(0, 4096) + "\u2026" : text;
    }
    private static string Classify(Exception ex, bool opening) {
        if (ex is TimeoutException) return opening ? "connectionTimeout" : "queryTimeout";
        for (Exception e = ex; e != null; e = e.InnerException) {
            var sql = e as SqlException;
            if (sql != null) {
                foreach (SqlError error in sql.Errors) {
                    switch (error.Number) {
                        case -2146893019: case -2146893022: case -2146762487:
                        case -2146762481: case -2146893016: return "tlsFailed";
                        case 18452: case 18456: case 18470: case 18487: case 18488: return "loginRejected";
                        case 4060: case 916: case 942: case 945: return "databaseUnavailable";
                        case 229: case 230: case 262: case 297: return "permissionDenied";
                        case -2: case 10060: return opening ? "connectionTimeout" : "queryTimeout";
                        case 2: case 26: case 40: case 53: case 64: case 233: case 10061: case 11001: return "networkFailed";
                    }
                }
            }
            var win = e as Win32Exception;
            if (win != null) {
                switch (win.NativeErrorCode) {
                    case -2146893019: case -2146893022: case -2146762487:
                    case -2146762481: case -2146893016: return "tlsFailed";
                    case 10060: return opening ? "connectionTimeout" : "queryTimeout";
                    case 53: case 64: case 10061: case 11001: return "networkFailed";
                }
            }
        }
        return opening ? "connectionFailed" : "queryFailed";
    }
    private static void Main() {
        var serializer = new JavaScriptSerializer { MaxJsonLength = MaxResponse, RecursionLimit = 16 };
        object response;
        bool opening = true;
        try {
            string input;
            using (var reader = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false, true))) {
                var buffer = new char[65537];
                int count = reader.ReadBlock(buffer, 0, buffer.Length);
                if (count == buffer.Length) throw new InvalidDataException();
                input = new string(buffer, 0, count);
            }
            var request = serializer.Deserialize<Dictionary<string, object>>(input);
            var sql = Str(request, "sql");
            var parameters = (Dictionary<string, object>)request["parameters"];
            bool preview = sql != Probe && sql != Databases && sql != Tables && sql != Columns;
            if (preview && (sql.Length > 10000 || !Preview.IsMatch(sql))) throw new InvalidDataException();
            int port = Num(request, "port");
            int connectTimeout = Num(request, "connectTimeout");
            int queryTimeout = Num(request, "queryTimeout");
            if (port < 1 || port > 65535 || connectTimeout < 1 || connectTimeout > 60 || queryTimeout < 1 || queryTimeout > 60) throw new InvalidDataException();
            int rowLimit = sql == Probe ? 1 : Num(parameters, "rowLimit");
            if (rowLimit < 1 || rowLimit > (preview ? 100 : MaxRows)) throw new InvalidDataException();
            var host = Str(request, "host");
            if (host.Length == 0 || host.Length > 253 || host.IndexOfAny(new[] { ',', ';', '\\', '/', '\r', '\n' }) >= 0) throw new InvalidDataException();
            var builder = new SqlConnectionStringBuilder();
            builder["Data Source"] = "tcp:" + host + "," + port.ToString(CultureInfo.InvariantCulture);
            builder["Initial Catalog"] = Str(request, "database");
            builder["Connect Timeout"] = connectTimeout;
            builder["Encrypt"] = true;
            builder["TrustServerCertificate"] = (bool)request["trustServerCertificate"];
            builder["Pooling"] = false;
            var rows = new List<Dictionary<string, object>>();
            using (var secret = new SecureString()) {
                foreach (char c in Str(request, "password")) secret.AppendChar(c);
                secret.MakeReadOnly();
                var credential = new SqlCredential(Str(request, "username"), secret);
                using (var conn = new SqlConnection(builder.ConnectionString, credential)) {
                    conn.Open();
                    opening = false;
                    using (var cmd = conn.CreateCommand()) {
                        cmd.CommandText = sql;
                        cmd.CommandTimeout = queryTimeout;
                        if (sql != Probe) cmd.Parameters.Add("@rowLimit", SqlDbType.Int).Value = rowLimit;
                        if (sql == Tables) cmd.Parameters.Add("@tableType", SqlDbType.NVarChar, 16).Value = "BASE TABLE";
                        if (sql == Columns) {
                            cmd.Parameters.Add("@schema", SqlDbType.NVarChar, 128).Value = Str(parameters, "schema");
                            cmd.Parameters.Add("@table", SqlDbType.NVarChar, 128).Value = Str(parameters, "table");
                        }
                        using (var reader = cmd.ExecuteReader(CommandBehavior.SequentialAccess)) {
                            int budget = 0;
                            while (reader.Read()) {
                                if (rows.Count >= rowLimit || reader.FieldCount > 16) throw new InvalidDataException();
                                var row = new Dictionary<string, object>();
                                for (int i = 0; i < reader.FieldCount; i++) {
                                    // Avoid materializing large LOBs from preview rows.
                                    object value;
                                    if (reader.IsDBNull(i)) value = null;
                                    else if (!preview && reader.GetFieldType(i) == typeof(string)) value = reader.GetString(i);
                                    else if (reader.GetFieldType(i) == typeof(byte[])) {
                                        long length = reader.GetBytes(i, 0, null, 0, 0);
                                        value = "<binary " + length + " bytes>";
                                    } else if (reader.GetFieldType(i) == typeof(string)) {
                                        var chars = new char[4097];
                                        long n = reader.GetChars(i, 0, chars, 0, chars.Length);
                                        value = new string(chars, 0, (int)Math.Min(n, 4096)) + (n > 4096 ? "\u2026" : "");
                                    } else value = SafeValue(reader.GetValue(i));
                                    var key = reader.GetName(i);
                                    budget += key.Length * 6 + (value == null ? 4 : Convert.ToString(value, CultureInfo.InvariantCulture).Length * 6) + 32;
                                    if (budget > MaxResponse - 65536) throw new InvalidDataException();
                                    row.Add(key, value);
                                }
                                rows.Add(row);
                            }
                            if (reader.NextResult()) throw new InvalidDataException();
                        }
                    }
                }
            }
            response = new { ok = true, rows = rows };
        } catch (Exception e) {
            response = new { ok = false, code = Classify(e, opening) };
        }
        try {
            using (var writer = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false))) {
                writer.Write(serializer.Serialize(response));
            }
        } catch { Environment.ExitCode = 1; }
    }
}
