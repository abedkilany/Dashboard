// Manually maintained to match app_ar.arb. Flutter localization generation was
// not run for this task.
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
}
