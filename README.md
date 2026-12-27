# Mashhad Auto Intelligence

**هوش بازار خودرو مشهد** یک برنامه محلی و ماژولار برای ثبت، پاک‌سازی، تحلیل و برآورد قیمت آگهی‌های خودروهای داخلی ایران است. رابط کاربری فارسی و RTL است و با Python 3.11+، SQLite، SQLAlchemy، Pandas، scikit-learn و Streamlit ساخته شده است.

> **صداقت داده:** برنامه هیچ داده نمونه‌ای را به‌عنوان بازار واقعی وارد نمی‌کند. fixturesهای آزمون در `tests/` کاملاً مصنوعی و برچسب‌خورده هستند. قیمت درخواستی با قیمت قطعی معامله متفاوت است و برآورد مدل تضمین ارزش خودرو نیست.

## 1. ارزیابی فنی و سخت‌افزار

نسخه اولیه برای لپ‌تاپ Windows 11 با Python 3.11، ۱۲ گیگابایت RAM، پردازنده Intel Core i5-1035G1 و SSD ۲۵۶ گیگابایت طراحی شده است. SQLite، مدل‌های درختی با تعداد محدود و پردازش محلی Pandas برای این مقیاس مناسب هستند؛ GPU، مدل زبانی بزرگ و سرور ابری لازم نیست.

SQLite برای یک کاربر محلی انتخاب شده است. برای چند کاربر هم‌زمان یا استقرار ابری باید لایه دسترسی داده به پایگاه‌داده شبکه‌ای منتقل شود؛ رابط و سرویس‌های تحلیلی برای این تغییر طراحی شده‌اند.

## 2. معماری نرم‌افزار

```text
app.py / dashboard/
       |
       v
services/       موارد استفاده، تراکنش‌ها، پشتیبان و صادرات
       |
       v
analytics/      آمار بازار و آگهی‌های مشابه
       |
       v
machine_learning/ مقایسه مدل‌ها و برآورد محافظه‌کارانه
       |
       v
database/       SQLAlchemy + Alembic + SQLite
```

رابط کاربری SQL خام اجرا نمی‌کند و مستقیماً مدل آموزش نمی‌دهد. اعتبارسنجی ورودی در مرز داده انجام می‌شود، سرویس‌ها تراکنش‌ها را مدیریت می‌کنند و آنالیز/ML فقط داده خوانده‌شده را مصرف می‌کنند.

| ماژول | مسئولیت |
|---|---|
| `config/` | تنظیمات محیطی، مسیرها و logging چرخان |
| `database/` | entities، repository، engine و migrationهای Alembic |
| `models/` | قراردادهای Pydantic برای ورودی، خروجی و فیلترها |
| `data_import/` | نرمال‌سازی اعداد/تاریخ‌ها، هدر فارسی/انگلیسی، CSV، Excel و API مجاز |
| `services/` | ایجاد/به‌روزرسانی آگهی، duplicate detection، تاریخچه قیمت، برآورد و assessment، backup و export |
| `analytics/` | میانگین، میانه، توزیع، روند، همبستگی و مقایسه گروه‌ها |
| `machine_learning/` | Linear Regression، Random Forest و Gradient Boosting |
| `dashboard/` | رابط فارسی RTL و صفحات مستقل Streamlit |
| `tests/` | آزمون‌های واحد و smoke test رابط |
| `telegram_bot/` | مرز توسعه آتی؛ در نسخه اولیه bot اجرا نمی‌شود |

## 3. طرح پایگاه‌داده

| جدول | محتوا و رابطه |
|---|---|
| `sources` | منبع آگهی و نوع آن (`manual`، `csv`، `excel`، `api`) |
| `vehicles` | برند و مدل قابل استفاده مجدد؛ کلید نرمال‌شده یکتا |
| `vehicle_specifications` | تیپ، سال ساخت، سوخت، گیربکس و مشخصات موتور برای هر variant |
| `listings` | آگهی، mileage، asking/transaction price، شهر، شرایط بدنه/رنگ، تصادف، منبع، URL و تاریخ‌ها |
| `price_history` | observations immutable قیمت درخواستی/معامله برای حفظ تغییرات |
| `alembic_version` | نسخه migration اعمال‌شده |

یک مدل می‌تواند چندین specification variant داشته باشد و هر آگهی به یک variant اشاره می‌کند؛ بنابراین سال‌ها و تیپ‌های مختلف بدون duplicated model ذخیره می‌شوند. URL و `(source, external_id)` برای duplicate detection استفاده می‌شوند. فهرست‌ها و foreign keyها برای فیلترها و یکپارچگی داده تعریف شده‌اند. SQLite foreign keys در هر connection فعال می‌شوند.

Migrationها versioned هستند؛ schema applied نباید به‌صورت ad-hoc ویرایش شود. برنامه هنگام راه‌اندازی migrationهای pending را اعمال می‌کند.

## 4. ساختار پروژه

```text
MashhadAutoIntelligence/
  app.py
  alembic.ini
  requirements.txt
  requirements-dev.txt
  pytest.ini
  config/
  database/alembic/versions/
  models/
  services/
  analytics/
  machine_learning/
  data_import/
  dashboard/views/
  telegram_bot/
  tests/
  data/
  exports/
  logs/
  docs/ARCHITECTURE.md
```

## 5. نصب و اجرا در Windows PowerShell

از ریشه پروژه شروع کنید (مسیر را با مسیر واقعی خود جایگزین کنید):

```powershell
cd C:\path\to\amirssh
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

اگر PowerShell اجرای script را مسدود کرد، سیاست کاربر فعلی را با این فرمان تغییر دهید:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

اجرای آزمون‌ها و برنامه:

```powershell
python -m pytest
streamlit run app.py
```

مرورگر به آدرس محلی نمایش‌داده‌شده توسط Streamlit باز می‌شود. برنامه به‌صورت خودکار پایگاه‌داده را می‌سازد و migrationها را اعمال می‌کند. برای اعمال دستی migrationها نیز:

```powershell
alembic upgrade head
```

پوشه‌های `data/`، `exports/` و `logs/` به‌صورت خودکار ساخته می‌شوند. پایگاه‌داده پیش‌فرض `data/mashhad_auto.db` است.

### تنظیمات محیطی

مسیرها را در PowerShell می‌توانید تغییر دهید:

```powershell
$env:MAI_DATA_DIR = "$PWD\data"
$env:MAI_EXPORTS_DIR = "$PWD\exports"
$env:MAI_LOGS_DIR = "$PWD\logs"
```

`MAI_DATABASE_URL` برای URL جایگزین SQLAlchemy در دسترس است؛ مقدار پیش‌فرض توصیه‌شده برای استفاده محلی تغییر ندهد. `MAI_MIN_TRAINING_ROWS` (پیش‌فرض ۱۲)، `MAI_MIN_COMPARABLE_LISTINGS` (پیش‌فرض ۳) و `MAI_RANDOM_STATE` (پیش‌فرض ۴۲) نیز قابل تنظیم هستند. رمزها و توکن‌ها را در کد یا Git نکنید؛ adapter API مجاز فقط نام متغیر محیطی توکن را دریافت می‌کند.

## 6. ورود داده

### دستی

از بخش **ثبت آگهی**، فیلدهای ضروری را پر کنید. برند، مدل، سال ساخت، کارکرد، قیمت درخواستی، شهر و تاریخ آگهی لازم هستند. سال ساخت و تاریخ می‌توانند میلادی یا شمسی باشند.

### CSV و Excel

از بخش **واردات داده** فایل `.csv`، `.xlsx` یا `.xls` خودتان را انتخاب کنید. هدرها می‌توانند انگلیسی یا فارسی باشند. قالب خالی از همان صفحه قابل دانلود است.

| فیلد canonical | نمونه هدر فارسی |
|---|---|
| `brand` | برند |
| `model` | مدل |
| `trim` | تیپ |
| `manufacturing_year` | سال ساخت |
| `fuel_type` | سوخت |
| `transmission_type` | گیربکس |
| `mileage_km` | کیلومتر / کارکرد |
| `asking_price_toman` | قیمت آگهی / قیمت |
| `transaction_price_toman` | قیمت معامله |
| `city` | شهر |
| `body_condition` | وضعیت بدنه |
| `paint_condition` | وضعیت رنگ |
| `accident_history` | سابقه تصادف |
| `listing_date` | تاریخ آگهی |
| `last_update_date` | تاریخ به‌روزرسانی |

سایر ستون‌های canonical در `data_import/importer.py` و `data_import/headers.py` فهرست شده‌اند. اعداد فارسی/عربی/انگلیسی، جداکننده هزار و اعشار پشتیبانی می‌شوند. قیمت با برچسب `ریال` فقط وقتی دقیقاً قابل تبدیل به تومان است تبدیل می‌شود. تاریخ‌های پشتیبانی‌شده شامل `2024-03-20`، `۱۴۰۳/۰۱/۰۱` و `1403/فروردین/01` هستند.

هر ردیف نامعتبر جداگانه در گزارش خطا ثبت می‌شود و ردیف‌های معتبر rollback نمی‌شوند. انتخاب `skip` یا `update` برای آگهی‌های تکراری وجود دارد. برنامه scraping غیرمجاز یا bypass protections انجام نمی‌دهد.

### API رسمی در آینده

`data_import/api.py` یک adapter عمومی برای endpoint رسمی HTTPS است که JSON را از همان pipeline اعتبارسنجی عبور می‌دهد. endpoint و توکن باید توسط کاربر/مدیر و با مجوز رسمی فراهم شوند؛ هیچ endpoint غیرمجاز یا collector پنهان در برنامه فعال نیست.

## 7. صفحات برنامه

- **داشبورد:** تعداد آگهی/مدل، میانگین و میانه، روند قیمت، توزیع، مدل‌های گران/ارزان، scatter کارکرد–قیمت و تغییرات اخیر.
- **ثبت آگهی:** ورود دستی با همان اعتبارسنجی import.
- **واردات داده:** CSV/Excel، گزارش ردیف‌ها، duplicate policy و قالب خالی.
- **تحلیل بازار:** فیلترها، توزیع، روند، سال ساخت، وضعیت بدنه، تیپ و همبستگی mileage–price.
- **دستیار خرید و فروش:** مشابه‌ها، outliers قیمت درخواستی، آموزش سه مدل، MAE/RMSE/R²، برآورد، confidence و محدودیت‌ها.
- **مدیریت داده:** backup، export CSV/Excel، کیفیت داده، به‌روزرسانی قیمت و تاریخچه.

## 8. مدل قیمت و محدودیت‌ها

سه مدل با یک preprocessing pipeline یکسان مقایسه می‌شوند: imputation numeric، one-hot encoding categorical و مدل رگرسیون. asking price هدف پیش‌فرض است و به‌عنوان feature ورودی استفاده نمی‌شود. هدف `transaction_price_toman` فقط زمانی قابل انتخاب است که observations کافی داشته باشد.

ارزیابی با holdout انجام می‌شود و MAE، RMSE و R² گزارش می‌شود. پس از انتخاب بهترین مدل بر اساس RMSE، pipeline نهایی روی تمام داده‌های معتبر refit می‌شود. حداقل ۱۲ ردیف آموزش و ۳ آگهی مشابه پیش‌فرض لازم است؛ در داده ناکافی هیچ برآوردی نمایش داده نمی‌شود. confidence بر اساس R²، تعداد مشابه و خطای نسبی تخمین زده می‌شود و هرگز guarantee نیست.

## 9. پشتیبان، صادرات و لاگ

از **مدیریت داده → ایجاد پشتیبان SQLite** یک snapshot consistent با SQLite backup API ساخته می‌شود و در `exports/backups/` قرار می‌گیرد. exports در `exports/` و log چرخان در `logs/application.log` نوشته می‌شود. این پوشه‌ها و database/model artifacts در `.gitignore` از Git خارج شده‌اند.

## 10. آزمون و توسعه

```powershell
python -m pytest
python -m compileall app.py config database models services analytics machine_learning data_import dashboard
```

آزمون‌ها normalization، Jalali/Gregorian dates، migrations، normalized entities، duplicates، price history، CSV/Excel، analytics، ML safeguards، backup/export و empty dashboard را پوشش می‌دهند. برای توسعه، معماری کامل در `docs/ARCHITECTURE.md` و roadmap زیر آمده است.

## 11. Roadmap و محدودیت‌های فعلی

انجام‌شده در این نسخه: پایگاه‌داده normalized، migrations، ورود دستی/CSV/Excel، validation، duplicate handling، analytics، سه مدل رگرسیون، assistant، dashboard RTL، backup/export و tests.

برای توسعه بعدی بدون بازنویسی کامل: adapterهای رسمی authorized collector، FastAPI، Telegram bot، cloud database، time-series forecasting، user accounts/access control، notification و personalized recommendations. این موارد در نسخه اولیه ادعا یا اجرا نشده‌اند.

محدودیت‌های مهم: SQLite برای یک کاربر محلی است؛ قیمت‌های آگهی لزوماً معامله واقعی نیستند؛ داده‌های ناقص و تغییرات سریع بازار می‌توانند خطای برآورد را افزایش دهند. برای تصمیم خرید/فروش، آگهی‌های مشابه، وضعیت فنی و قیمت واقعی معامله را نیز بررسی کنید.
