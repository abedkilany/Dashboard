#include <flutter/dart_project.h>
#include <flutter/flutter_view_controller.h>
#include <flutter/method_channel.h>
#include <flutter/standard_method_codec.h>
#include <windows.h>
#include <wincrypt.h>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <memory>
#include <exception>
#include <optional>
#include <sstream>
#include <string>
#include <vector>

#include "flutter/generated_plugin_registrant.h"

namespace {
constexpr wchar_t kWindowClassName[] = L"DASHBOARD_FLUTTER_RUNNER";
constexpr wchar_t kWindowTitle[] = L"Dashboard";

struct HostState {
  std::unique_ptr<flutter::FlutterViewController> controller;
  HWND flutter_view = nullptr;
};

LRESULT CALLBACK WindowProc(HWND hwnd, UINT message, WPARAM wparam,
                            LPARAM lparam) noexcept {
  auto* host = reinterpret_cast<HostState*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
  if (host && host->controller) {
    const std::optional<LRESULT> handled =
        host->controller->HandleTopLevelWindowProc(hwnd, message, wparam, lparam);
    if (handled) return *handled;
  }

  switch (message) {
    case WM_SIZE:
      if (host && host->flutter_view) {
        MoveWindow(host->flutter_view, 0, 0, LOWORD(lparam), HIWORD(lparam), TRUE);
      }
      return 0;
    case WM_FONTCHANGE:
      if (host && host->controller) host->controller->engine()->ReloadSystemFonts();
      break;
    case WM_DESTROY:
      PostQuitMessage(0);
      return 0;
  }
  return DefWindowProcW(hwnd, message, wparam, lparam);
}

std::string ToIso8601(const FILETIME& file_time) {
  SYSTEMTIME value{};
  if (!FileTimeToSystemTime(&file_time, &value)) return {};
  char text[32]{};
  std::snprintf(text, sizeof(text), "%04u-%02u-%02uT%02u:%02u:%02uZ",
                static_cast<unsigned>(value.wYear), static_cast<unsigned>(value.wMonth),
                static_cast<unsigned>(value.wDay), static_cast<unsigned>(value.wHour),
                static_cast<unsigned>(value.wMinute), static_cast<unsigned>(value.wSecond));
  return text;
}

std::string ToHex(const std::vector<BYTE>& bytes) {
  std::ostringstream result;
  result << std::hex << std::setfill('0');
  for (const BYTE byte : bytes) result << std::setw(2) << static_cast<int>(byte);
  return result.str();
}

bool ValidatePem(const std::vector<uint8_t>& input, flutter::EncodableMap* result,
                 std::string* error) {
  constexpr size_t kMaximumPemBytes = 64 * 1024;
  if (input.empty() || input.size() > kMaximumPemBytes) {
    *error = "certificateSizeInvalid";
    return false;
  }
  const std::string pem(input.begin(), input.end());
  constexpr char kBegin[] = "-----BEGIN CERTIFICATE-----";
  constexpr char kEnd[] = "-----END CERTIFICATE-----";
  const size_t begin = pem.find(kBegin);
  const size_t end = pem.find(kEnd);
  if (begin == std::string::npos || end == std::string::npos ||
      end <= begin + sizeof(kBegin) - 1 ||
      pem.find(kBegin, begin + sizeof(kBegin) - 1) != std::string::npos ||
      pem.find(kEnd, end + sizeof(kEnd) - 1) != std::string::npos ||
      pem.find_first_not_of(" \t\r\n", 0) < begin ||
      pem.find_first_not_of(" \t\r\n", end + sizeof(kEnd) - 1) != std::string::npos) {
    *error = "certificatePemInvalid";
    return false;
  }
  // Reject embedded control characters or non-base64 payloads before CryptoAPI.
  const size_t body_start = begin + sizeof(kBegin) - 1;
  for (size_t i = body_start; i < end; ++i) {
    const char ch = pem[i];
    const bool valid = (ch >= 'A' && ch <= 'Z') ||
        (ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') ||
        ch == '+' || ch == '/' || ch == '=' || ch == '\r' || ch == '\n';
    if (!valid) { *error = "certificatePemInvalid"; return false; }
  }
  const DWORD pem_length = static_cast<DWORD>(pem.size());
  DWORD der_length = 0;
  if (!CryptStringToBinaryA(pem.c_str(), pem_length, CRYPT_STRING_BASE64HEADER,
                            nullptr, &der_length, nullptr, nullptr) ||
      der_length == 0 || der_length > kMaximumPemBytes) {
    *error = "certificatePemInvalid";
    return false;
  }
  std::vector<BYTE> der(der_length);
  if (!CryptStringToBinaryA(pem.c_str(), pem_length, CRYPT_STRING_BASE64HEADER,
                            der.data(), &der_length, nullptr, nullptr)) {
    *error = "certificatePemInvalid";
    return false;
  }
  PCCERT_CONTEXT cert = CertCreateCertificateContext(
      X509_ASN_ENCODING | PKCS_7_ASN_ENCODING, der.data(), der_length);
  if (!cert) {
    *error = "certificateInvalid";
    return false;
  }
  const PCCERT_EXTENSION constraints_extension = CertFindExtension(
      szOID_BASIC_CONSTRAINTS2, cert->pCertInfo->cExtension,
      cert->pCertInfo->rgExtension);
  PCERT_BASIC_CONSTRAINTS2_INFO constraints = nullptr;
  DWORD constraints_size = 0;
  const bool constraints_decoded = constraints_extension && CryptDecodeObjectEx(
      X509_ASN_ENCODING, X509_BASIC_CONSTRAINTS2,
      constraints_extension->Value.pbData, constraints_extension->Value.cbData,
      CRYPT_DECODE_ALLOC_FLAG, nullptr, &constraints, &constraints_size);
  const bool is_ca = constraints_decoded && constraints && constraints->fCA;
  if (constraints) LocalFree(constraints);
  if (!is_ca) {
    CertFreeCertificateContext(cert);
    *error = "certificateNotCa";
    return false;
  }
  std::wstring subject;
  const DWORD subject_size = CertGetNameStringW(
      cert, CERT_NAME_SIMPLE_DISPLAY_TYPE, 0, nullptr, nullptr, 0);
  if (subject_size > 1 && subject_size < 4096) {
    subject.resize(subject_size);
    CertGetNameStringW(cert, CERT_NAME_SIMPLE_DISPLAY_TYPE, 0, nullptr,
                       subject.data(), subject_size);
    if (!subject.empty() && subject.back() == L'\0') subject.pop_back();
  }
  DWORD hash_size = 0;
  if (!CertGetCertificateContextProperty(cert, CERT_SHA256_HASH_PROP_ID,
                                         nullptr, &hash_size) ||
      hash_size != 32) {
    CertFreeCertificateContext(cert);
    *error = "certificateFingerprintFailed";
    return false;
  }
  std::vector<BYTE> hash(hash_size);
  if (!CertGetCertificateContextProperty(cert, CERT_SHA256_HASH_PROP_ID,
                                         hash.data(), &hash_size)) {
    CertFreeCertificateContext(cert);
    *error = "certificateFingerprintFailed";
    return false;
  }
  const LONG validity = CertVerifyTimeValidity(nullptr, cert->pCertInfo);
  if (validity != 0) {
    CertFreeCertificateContext(cert);
    *error = validity < 0 ? "certificateNotYetValid" : "certificateExpired";
    return false;
  }
  std::string subject_utf8;
  if (!subject.empty()) {
    const int count = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS,
        subject.data(), static_cast<int>(subject.size()), nullptr, 0, nullptr, nullptr);
    if (count <= 0) {
      CertFreeCertificateContext(cert);
      *error = "certificateMetadataInvalid";
      return false;
    }
    subject_utf8.resize(static_cast<size_t>(count));
    if (WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, subject.data(),
        static_cast<int>(subject.size()), subject_utf8.data(), count, nullptr, nullptr) != count) {
      CertFreeCertificateContext(cert);
      *error = "certificateMetadataInvalid";
      return false;
    }
  }
  (*result)[flutter::EncodableValue("subject")] =
      flutter::EncodableValue(subject_utf8);
  (*result)[flutter::EncodableValue("fingerprintSha256")] =
      flutter::EncodableValue(ToHex(hash));
  (*result)[flutter::EncodableValue("notBefore")] =
      flutter::EncodableValue(ToIso8601(cert->pCertInfo->NotBefore));
  (*result)[flutter::EncodableValue("notAfter")] =
      flutter::EncodableValue(ToIso8601(cert->pCertInfo->NotAfter));
  CertFreeCertificateContext(cert);
  return true;
}
}  // namespace

int APIENTRY wWinMain(HINSTANCE instance, HINSTANCE, wchar_t*, int show_command) {
  if (FAILED(CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED))) return EXIT_FAILURE;

  WNDCLASSW window_class{};
  window_class.hInstance = instance;
  window_class.lpfnWndProc = WindowProc;
  window_class.lpszClassName = kWindowClassName;
  window_class.hCursor = LoadCursorW(nullptr, IDC_ARROW);
  if (!RegisterClassW(&window_class)) {
    CoUninitialize();
    return EXIT_FAILURE;
  }

  RECT bounds{0, 0, 1280, 800};
  AdjustWindowRect(&bounds, WS_OVERLAPPEDWINDOW, FALSE);
  HWND hwnd = CreateWindowExW(0, kWindowClassName, kWindowTitle,
      WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT,
      bounds.right - bounds.left, bounds.bottom - bounds.top,
      nullptr, nullptr, instance, nullptr);
  if (!hwnd) {
    CoUninitialize();
    return EXIT_FAILURE;
  }

  HostState host;
  flutter::DartProject project(L"data");
  RECT client{};
  GetClientRect(hwnd, &client);
  host.controller = std::make_unique<flutter::FlutterViewController>(
      client.right - client.left, client.bottom - client.top, project);
  if (!host.controller->engine() || !host.controller->view()) {
    DestroyWindow(hwnd);
    CoUninitialize();
    return EXIT_FAILURE;
  }
  RegisterPlugins(host.controller->engine());
  auto certificate_channel = std::make_unique<flutter::MethodChannel<flutter::EncodableValue>>(
      host.controller->engine()->messenger(), "dashboard/certificate_trust",
      &flutter::StandardMethodCodec::GetInstance());
  certificate_channel->SetMethodCallHandler(
      [](const flutter::MethodCall<flutter::EncodableValue>& call,
         std::unique_ptr<flutter::MethodResult<flutter::EncodableValue>> result) {
        if (call.method_name() != "validatePem") {
          result->NotImplemented();
          return;
        }
        const auto* bytes = std::get_if<std::vector<uint8_t>>(call.arguments());
        if (!bytes) {
          result->Error("certificatePemInvalid", "Expected PEM bytes.");
          return;
        }
        flutter::EncodableMap metadata;
        std::string error;
        try {
          if (!ValidatePem(*bytes, &metadata, &error)) {
            result->Error(error, "Certificate validation failed.");
            return;
          }
          result->Success(flutter::EncodableValue(metadata));
        } catch (...) {
          result->Error("certificateValidationFailed", "Certificate validation failed.");
        }
      });
  host.flutter_view = host.controller->view()->GetNativeWindow();
  SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(&host));
  SetParent(host.flutter_view, hwnd);
  MoveWindow(host.flutter_view, 0, 0, client.right, client.bottom, TRUE);
  ShowWindow(hwnd, show_command);
  UpdateWindow(hwnd);
  host.controller->ForceRedraw();

  MSG message{};
  while (GetMessageW(&message, nullptr, 0, 0) > 0) {
    TranslateMessage(&message);
    DispatchMessageW(&message);
  }
  host.controller.reset();
  UnregisterClassW(kWindowClassName, instance);
  CoUninitialize();
  return static_cast<int>(message.wParam);
}
