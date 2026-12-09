// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Arabic (`ar`).
class AppLocalizationsAr extends AppLocalizations {
  AppLocalizationsAr([String locale = 'ar']) : super(locale);

  @override
  String get appTitle => 'لوحة المعلومات';

  @override
  String get welcomeHeading => 'مساحة التحليلات الخاصة بك';

  @override
  String get welcomeBody => 'اربط مصدر بيانات لبدء استكشاف مقاييس مؤسستك.';

  @override
  String get sampleCardLabel => 'سجلات تجريبية';

  @override
  String get visualizationTypeKpi => 'مؤشر الأداء الرئيسي';

  @override
  String get visualizationTypeChart => 'مخطط';

  @override
  String get visualizationTypeTable => 'جدول';

  @override
  String get visualizationStatusComplete => 'مكتمل';

  @override
  String get visualizationStatusPartial => 'نتائج جزئية';

  @override
  String get visualizationStatusUnavailable => 'البيانات غير متاحة';

  @override
  String get visualizationStateValue => 'متاح';

  @override
  String get visualizationStateMissing => 'مفقود';

  @override
  String get visualizationStateNull => 'لا توجد قيمة';

  @override
  String get visualizationStateInvalid => 'قيمة غير صالحة';

  @override
  String get visualizationStateStale => 'قديم';

  @override
  String get visualizationStateUnavailable => 'غير متاح';

  @override
  String get visualizationStateUnsupported => 'غير مدعوم';

  @override
  String get dashboardAccessibilityFocusHint =>
      'اضغط على مفتاح Tab للتركيز على هذا العرض. يظل محتواه متاحًا لقارئ الشاشة.';

  @override
  String get dashboardUnknownLabel => 'عرض لوحة المعلومات';

  @override
  String get dashboardSampleNotice =>
      'بيانات تجريبية اصطناعية. لا يوجد مصدر مباشر متصل.';

  @override
  String get dashboardFilterHeading => 'تصفية لوحة المعلومات';

  @override
  String get dashboardRegion => 'المنطقة';

  @override
  String get dashboardAllRegions => 'كل المناطق';

  @override
  String get dashboardNorth => 'الشمال';

  @override
  String get dashboardSouth => 'الجنوب';

  @override
  String get dashboardApplyFilter => 'تطبيق التصفية';

  @override
  String get dashboardExportPage => 'طلب تصدير الصفحة الحالية';

  @override
  String get dashboardOrders => 'الطلبات';

  @override
  String get dashboardAverageOrder => 'متوسط قيمة الطلب';

  @override
  String get dashboardOrdersTrend => 'اتجاه الطلبات';

  @override
  String get dashboardMonth => 'الشهر';

  @override
  String get dashboardJanuary => 'يناير';

  @override
  String get dashboardFebruary => 'فبراير';

  @override
  String get dashboardMarch => 'مارس';

  @override
  String get dashboardOrdersByRegion => 'الطلبات حسب المنطقة';

  @override
  String get connectionSetupHeading => 'الاتصال بخدمة لوحة المعلومات';

  @override
  String get connectionSetupBody =>
      'يظهر عنوان الخدمة أدناه. ستظل بيانات لوحة المعلومات غير متاحة حتى إعداد موفر تسجيل دخول موثوق.';

  @override
  String get connectionServerOrigin => 'عنوان خدمة لوحة المعلومات';

  @override
  String get connectionOriginMissing =>
      'لم يتم إعداد عنوان الخدمة. عيّن DASHBOARD_API_ORIGIN إلى عنوان HTTP أو HTTPS الذي يقدمه المسؤول.';

  @override
  String get connectionSessionMissing =>
      'لم يتم إعداد تسجيل الدخول الموثق لهذا التطبيق. تواصل مع المسؤول لإكمال إعداد تسجيل الدخول.';

  @override
  String get connectionOpenDashboard => 'فتح لوحة المعلومات';

  @override
  String get dashboardLoadUnavailable => 'لوحة المعلومات غير متاحة حاليًا.';

  @override
  String get dashboardFilterApplied => 'تم تطبيق التصفية.';

  @override
  String get dashboardInteractionUnavailable => 'تعذر تطبيق هذه التصفية.';

  @override
  String get dashboardExportRequested => 'تم إرسال طلب تصدير الصفحة الحالية.';

  @override
  String get dashboardExportUnavailable => 'تعذر طلب هذا التصدير.';

  @override
  String get dashboardYes => 'نعم';

  @override
  String get dashboardNo => 'لا';
}
