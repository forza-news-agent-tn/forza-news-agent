# وكيل أخبار النجم الساحلي (Blogger فقط)

وكيل مستقل يخدم على GitHub Actions (مجاني) من حساباتك:
1. يجيب أخبار النجم الساحلي من Google News، ويقبل برك المصادر الموثوقة (قائمة `TRUSTED_SOURCES` في الكود).
2. Gemini يختار ويكتب بالعربية (يترجم، يتفادى المكرر، الخبر غير الرسمي يتكتب "في انتظار التأكيد").
3. الكود يضيف سطر المصدر برابط الخبر الأصلي بنفسو (مش الذكاء الاصطناعي)، ويحذف أي HTML ما عدا فقرات وخط غليظ/مائل.
4. ينشر في Blogger. ما فماش فيسبوك.

يخدم كل 6 سوايع. الوضع المبدئي: **تجربة بدون نشر**.

## الملفات
- `agent.py`: كود الوكيل.
- `.github/workflows/news.yml`: التوقيت.
- `posted.json`: ذاكرة الأخبار المنشورة.

## الإعداد (Secrets في المستودع)
Settings ثم Secrets and variables ثم Actions:

| الاسم | شنية |
|---|---|
| `GEMINI_API_KEY` | مفتاح Gemini |
| `GOOGLE_CLIENT_ID` | OAuth client (Web) |
| `GOOGLE_CLIENT_SECRET` | سر الـ client |
| `GOOGLE_REFRESH_TOKEN` | توكن الدخول لـ Blogger (scope: `https://www.googleapis.com/auth/blogger`) |
| `BLOGGER_BLOG_ID` | معرف المدونة (forza-ess.net: `6152839707014702340`) |

الحساب اللي ياخذ التوكن لازم يكون مالك المدونة أو مدعو ككاتب (Author) فيها.

## الوضع التجريبي والنشر الحقيقي
- متغير `DRY_RUN` (Settings ثم Variables ثم Actions): أي قيمة غير `0` (أو كان ما فماش متغير) = يطبع المقالات في السجل بدون نشر، مع الخبر الأصلي والرابط باش تقارن.
- للنشر الحقيقي: حط `DRY_RUN` = `0` بعد ما تتأكد من نتيجة التجربة.

## تجربة
Actions ثم news-agent ثم Run workflow، وافتح خطوة "run the agent" في السجل.

## متغيرات اختيارية
- `MAX_POSTS_PER_RUN` (مبدئي 2)، `MAX_AGE_HOURS` (مبدئي 48)
- `TRUSTED_SOURCES`: أسماء مصادر مفصولة بـ `|`
- `NEWS_QUERIES`: كلمات البحث مفصولة بـ `|`
- `GEMINI_MODEL`: مبدئي `gemini-flash-latest`
