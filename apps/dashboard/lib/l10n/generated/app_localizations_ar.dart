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
  String get sessionTokenLabel => 'رمز تسجيل الدخول التجريبي';

  @override
  String get sessionTokenHint => 'أدخل رمزًا قصير الأجل يقدمه المسؤول.';

  @override
  String get sessionSignIn => 'تسجيل الدخول';

  @override
  String get sessionSignOut => 'تسجيل الخروج';

  @override
  String get sessionSignInDenied => 'تم رفض تسجيل الدخول أو تعذر إنشاء الجلسة.';

  @override
  String get sessionOriginInvalid => 'استخدم HTTPS للخدمات البعيدة. يُسمح بـ HTTP للاتصال المحلي فقط.';

  @override
  String get runtimeWorkspace => 'إعداد التشغيل';
  @override
  String get runtimeSourceId => 'معرّف المصدر';
  @override
  String get runtimeSourceName => 'اسم المصدر';
  @override
  String get runtimeSecretReference => 'مرجع السر المُعد مسبقًا';
  @override
  String get runtimeSchemaName => 'المخطط (اختياري)';
  @override
  String get runtimeObjectName => 'الكائن (اختياري)';
  @override
  String get runtimeRegisterSource => 'تسجيل مصدر PostgreSQL للقراءة فقط';
  @override
  String get runtimeDiscoverSource => 'اكتشاف المصدر';
  @override
  String get runtimeReadCatalog => 'تحديث الفهرس';
  @override
  String get runtimeMappingId => 'معرّف التعيين';
  @override
  String get runtimeMappingRevision => 'مراجعة التعيين';
  @override
  String get runtimeDecisionToken => 'رمز قرار التعيين';
  @override
  String get runtimeApproveMapping => 'الموافقة على التعيين';
  @override
  String get runtimeDatasetId => 'معرّف مجموعة البيانات';
  @override
  String get runtimeStartSync => 'بدء المزامنة';
  @override
  String get runtimeSyncId => 'معرّف المزامنة';
  @override
  String get runtimeCheckSync => 'التحقق من حالة المزامنة';
  @override
  String get runtimeManagementOutput => 'أحدث استجابة من الخادم';
  @override
  String get runtimeOperationFailed => 'تعذرت العملية أو أنها غير متاحة. تحقق من التفاصيل وحاول مرة أخرى.';
  @override
  String get runtimeModelId => 'معرّف النموذج الدلالي';
  @override
  String get runtimeModelJson => 'JSON للنموذج الدلالي';
  @override
  String get runtimeSaveModel => 'حفظ النموذج الدلالي';
  @override
  String get runtimeKpiId => 'معرّف مؤشر الأداء';
  @override
  String get runtimeKpiVersion => 'إصدار مؤشر الأداء';
  @override
  String get runtimeKpiJson => 'JSON لتعريف مؤشر الأداء';
  @override
  String get runtimeSaveKpi => 'حفظ تعريف مؤشر الأداء';
  @override
  String get runtimeDashboardId => 'معرّف لوحة المعلومات';
  @override
  String get runtimeDashboardLayoutJson => 'JSON لتخطيط لوحة المعلومات';
  @override
  String get runtimeExpectedRevision => 'مراجعة لوحة المعلومات المتوقعة (اتركها فارغة للوحة جديدة)';
  @override
  String get runtimeSaveDashboard => 'حفظ تخطيط لوحة المعلومات';
  @override
  String get runtimeViewResults => 'العودة إلى نتائج لوحة المعلومات';
  @override
  String get runtimeSourceRevision => 'مراجعة المصدر';
  @override
  String get runtimeObjectId => 'معرّف كائن الفهرس';
  @override
  String get runtimeFieldId => 'معرّف حقل الفهرس';
  @override
  String get runtimeSchemaFingerprint => 'بصمة المخطط';
  @override
  String get runtimeTargetId => 'معرّف الهدف الدلالي';
  @override
  String get runtimeRequestId => 'معرّف طلب التعيين';
  @override
  String get runtimeCreateMappingDraft => 'إعداد مسودة التعيين';
  @override
  String get runtimeCatalogPageToken => 'رمز متابعة الفهرس (اختياري)';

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

  @override
  String get localWorkspaceNameLabel => 'اسم مساحة العمل';

  @override
  String get localSaveWorkspace => 'حفظ محليًا';

  @override
  String get localConfigureConnection => 'إعداد اتصال قاعدة بيانات';

  @override
  String get localWorkspaceSaved => 'تم حفظ اسم مساحة العمل على هذا الجهاز.';

  @override
  String get localWorkspaceNameInvalid =>
      'أدخل اسمًا لمساحة العمل من حرف واحد إلى 80 حرفًا.';

  @override
  String get localStorageUnavailable => 'تعذر فتح البيانات المحلية أو حفظها.';

  @override
  String get localStorageNote =>
      'تُحفظ تفضيلات مساحة العمل والسجلات الاصطناعية على هذا الجهاز.';

  @override
  String get localSyntheticTotalsHeading => 'الإجماليات الاصطناعية حسب المنطقة';

  @override
  String get localRetry => 'إعادة المحاولة';

  @override
  String get sqlServerSetupHeading => 'الاتصال بـ Microsoft SQL Server';
  @override
  String get sqlServerConnectionBody => 'تُحفظ إعدادات الاتصال وكلمات المرور في مخازن الجهاز المحلية الآمنة. استخدم حساباً للقراءة فقط.';
  @override
  String get sqlServerAdvancedSettings => 'إعدادات الأمان المتقدمة';
  @override
  String get sqlServerTlsRequired => 'التشفير إلزامي دائماً. التحقق من الشهادة مفعّل افتراضياً.';
  @override
  String get sqlServerCertificateHostName => 'اسم المضيف المتوقع في الشهادة (اختياري)';
  @override
  String get sqlServerConnectTimeout => 'مهلة الاتصال (بالثواني)';
  @override
  String get sqlServerTimeoutRange => 'أدخل مهلة من 1 إلى 60 ثانية.';
  @override
  String get sqlServerCustomCaUnavailable => 'استيراد جهة إصدار شهادات مخصصة غير متاح حالياً. استخدم شهادة موثوقة على هذا الجهاز.';
  @override
  String get sqlServerForgetConfirmationTitle => 'هل تريد نسيان هذا الاتصال؟';
  @override
  String get sqlServerForgetConfirmationBody => 'سيؤدي ذلك إلى إزالة الاتصال المحفوظ وكلمة مروره من هذا الجهاز.';
  @override
  String get localCancel => 'إلغاء';
  @override
  String get sqlServerCustomCaAvailableNote => 'على Windows، تُخزَّن شهادات جهات الإصدار المستوردة في بيانات التطبيق الخاصة ولا تُستخدم لهذا الاتصال إلا بعد التأكيد.';
  @override
  String get sqlServerImportCertificate => 'استيراد شهادة جهة إصدار موثوقة (PEM)';
  @override
  String get sqlServerTrustCertificateTitle => 'هل تريد الوثوق بجهة إصدار الشهادة هذه؟';
  @override
  String get sqlServerTrustCertificateBody => 'راجع هوية الشهادة ونطاق الاتصال أدناه. يتيح الوثوق بها استخدام جهة الإصدار للتحقق من شهادة الخادم لهذا الاتصال. أكّد ذلك قبل إرسال كلمة المرور.';
  @override
  String get sqlServerTrustCertificateConfirm => 'الوثوق لهذا الاتصال';
  @override
  String get sqlServerPemFileType => 'شهادة PEM';

  @override
  String get sqlServerCertificateTrustUnavailable => 'شهادة جهة الإصدار المحددة مفقودة أو غير صالحة أو منتهية أو غير مطابقة لهذا الاتصال. استورد شهادة صالحة أو أزل الاختيار. [DB-CA]';

  @override
  String get sqlServerCertificateConsentRequired => 'أكّد الثقة لهذا الاتصال وأعد إدخال كلمة المرور. [DB-CA-CONSENT]';

  @override
  String get sqlServerResetCertificate => 'إزالة جهة الإصدار المحددة';

  @override
  String get sqlServerCertificateResetNote => 'تمت إزالة اختيار الشهادة من المسودة. أدخل كلمة المرور واختبر الاتصال لحفظ التغيير؛ يبقى الاتصال المحفوظ دون تغيير حتى ينجح التحقق.';

  @override
  String get sqlServerCertificateImportFailed => 'تعذر التحقق من الشهادة أو استيرادها. اختر شهادة جهة إصدار PEM صالحة وغير منتهية.';
  @override
  String get sqlServerProfileName => 'اسم الاتصال';
  @override
  String get sqlServerHost => 'مضيف الخادم';
  @override
  String get sqlServerPort => 'المنفذ';
  @override
  String get sqlServerDatabase => 'قاعدة البيانات';
  @override
  String get sqlServerUsername => 'اسم المستخدم';
  @override
  String get sqlServerPassword => 'كلمة المرور';
  @override
  String get sqlServerSaveConnect => 'اختبار الاتصال وحفظه';
  @override
  String get sqlServerTestPassed => 'تم التحقق من الاتصال المشفر. التحقق من الشهادة مفعّل.';
  @override
  String get sqlServerTestFailed => 'تعذر التحقق من الاتصال. راجع الإعدادات وإمكانية الوصول إلى الشبكة والشهادة.';
  @override
  String get sqlServerDiscoverTables => 'اكتشاف الجداول';
  @override
  String get sqlServerSelectTable => 'الجدول';
  @override
  String get sqlServerSelectColumns => 'الأعمدة المطلوب معاينتها';
  @override
  String get sqlServerReadPreview => 'قراءة 100 صف كحد أقصى';
  @override
  String get sqlServerNoTables => 'لا توجد جداول متاحة لهذا الحساب.';
  @override
  String get sqlServerPreviewLimit => 'تقتصر المعاينة على 100 صف و16 عمودًا وتستخدم استعلام SELECT للقراءة فقط.';
  @override
  String get sqlServerSavedProfiles => 'الاتصالات المحفوظة';
  @override
  String get sqlServerDeleteProfile => 'نسيان الاتصال';
  @override
  String get sqlServerProfileDeleted => 'تمت إزالة الاتصال وكلمة المرور المحفوظة.';
  @override
  String get sqlServerNetworkFailed => 'فشل الاتصال بالشبكة. تحقق من عنوان الخادم والمنفذ وجدار الحماية. [DB-NETWORK]';

  @override
  String get sqlServerConnectionTimeout => 'انتهت مهلة الاتصال. تحقق من إمكانية الوصول إلى خادم SQL والمنفذ المحدد. [DB-TIMEOUT]';

  @override
  String get sqlServerTlsFailed => 'فشل الاتصال الآمن. تحقق من شهادة الخادم وجهة إصدارها الموثوقة وتطابق اسم الخادم. [DB-TLS]';

  @override
  String get sqlServerNativeTlsUnavailable => 'تعذر تحميل مكون TLS المرفق للتطبيق. تواصل مع الدعم الفني. [DB-TLS-RUNTIME]';

  @override
  String get sqlServerLoginRejected => 'رفض خادم SQL تسجيل الدخول. تحقق من اسم المستخدم وكلمة المرور وإعدادات المصادقة. [DB-LOGIN]';

  @override
  String get sqlServerDatabaseUnavailable => 'تعذر فتح قاعدة البيانات المطلوبة. تحقق من اسمها وتوفرها وصلاحية الوصول إليها. [DB-DATABASE]';

  @override
  String get sqlServerPermissionDenied => 'رفض خادم SQL صلاحية القراءة المطلوبة. اطلب من المسؤول مراجعة صلاحيات حساب القراءة فقط. [DB-PERMISSION]';

  @override
  String get sqlServerQueryTimeout => 'انتهت مهلة استعلام التحقق بعد فتح الاتصال. [DB-QUERY-TIMEOUT]';

  @override
  String get sqlServerQueryFailed => 'تم فتح الاتصال ولكن فشل استعلام التحقق للقراءة فقط. [DB-QUERY]';

  @override
  String get sqlServerConnectionCheckFailed => 'أعاد استعلام التحقق نتيجة غير متوقعة. تواصل مع الدعم الفني. [DB-PROBE]';

  @override
  String get sqlServerCredentialUnavailable => 'تعذر الوصول إلى مخزن بيانات الاعتماد الآمن المحلي. [DB-CREDENTIAL]';

  @override
  String get sqlServerProfileSaveFailed => 'نجح التحقق من الاتصال ولكن تعذر حفظ إعداداته محلياً. [DB-SAVE]';

  @override
  String get sqlServerPasswordNeeded => 'أدخل كلمة مرور أو اختر اتصالًا محفوظًا ببيانات اعتماد مخزنة.';
  @override
  String get sqlServerTableLoadFailed => 'فشل اكتشاف الجداول أو أنه غير متاح.';
  @override
  String get sqlServerPreviewLoadFailed => 'تعذر تحميل معاينة الجدول المحدودة.';
  @override
  String get sqlServerCompatibilityMode => 'الوثوق بشهادة الخادم (وضع التوافق)';
  @override
  String get sqlServerCompatibilitySubtitle => 'لخادم معروف ذي شهادة غير موثوقة فقط. يبقى التشفير مفعّلاً.';
  @override
  String get sqlServerCompatibilityTitle => 'الاتصال دون التحقق من هوية الخادم؟';
  @override
  String get sqlServerCompatibilityWarning => 'الاتصال مشفر لكن هوية الخادم غير مؤكدة. قد يتلقى خادم منتحل بيانات الاعتماد أو البيانات. استخدمه فقط لوجهة موثوقة صراحة، وفضّل شهادة موثقة.';
  @override
  String get sqlServerCompatibilityConfirm => 'قبول المخاطر والاتصال';
  @override
  String get sqlServerCompatibilityConnected => 'تم الاتصال بالتشفير؛ لم يتم التحقق من هوية الخادم.';
  @override
  String get sqlServerInitialDatabase => 'قاعدة البداية (افتراضياً master)';
  @override
  String get sqlServerAvailableDatabases => 'قواعد البيانات المتاحة';
  @override
  String get sqlServerChooseDatabases => 'اختيار قواعد البيانات';
  @override
  String get sqlServerApplyDatabases => 'تطبيق الاختيار';
  @override
  String get sqlServerActiveDatabase => 'استعراض قاعدة مختارة';
  @override
  String get sqlServerRefreshDatabases => 'تحديث قواعد البيانات';
  @override
  String get sqlServerCatalogLoadFailed => 'فشل اكتشاف قواعد البيانات. [DB-CATALOG]';
  @override
  String get sqlServerCatalogLimitExceeded => 'تجاوز الجرد الحد المدعوم؛ لم يُقبل جرد جزئي. [DB-CATALOG-LIMIT]';
}
