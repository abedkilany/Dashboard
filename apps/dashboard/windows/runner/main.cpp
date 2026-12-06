#include <flutter/dart_project.h>
#include <flutter/flutter_view_controller.h>
#include <windows.h>

#include <cstdlib>
#include <memory>
#include <optional>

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
