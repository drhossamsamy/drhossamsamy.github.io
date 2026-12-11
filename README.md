# موقع د. حسام سامي — ملفات جاهزة للنشر

صفحة واحدة عربي (RTL) + نسخة إنجليزية، من غير أي مكتبات أو بناء. ارفع المجلد زي ما هو.

## الملفات
- `index.html` — الصفحة الرئيسية العربية (الاسم + أحدث المقالات + الفيديوهات + كارت يوتيوب)
- `articles/index.html` — أرشيف كل المقالات بالتصنيفات
- `build/build.py` — السكريبت اللي بيولّد صفحات المقالات والأرشيف والـsitemap
- `about.html` — صفحة النبذة والخبرة والمهارات (عربي)
- `en/index.html` — الصفحة الرئيسية الإنجليزية
- `en/about.html` — صفحة النبذة (إنجليزي)
- `assets/style.css` — التنسيق (مشترك بين النسختين)
- `assets/favicon.svg` — أيقونة المتصفح
- `robots.txt` — يسمح لمحركات البحث بالدخول ويشير للخريطة
- `sitemap.xml` — خريطة الموقع
- `README.md` — الملف ده

## العنوان الحالي
الموقع منشور على **https://drhossamsamy.github.io** (حساب GitHub باسم `drhossamsamy` — الاسم `hossamsamy` كان محجوز).
كل روابط canonical وhreflang والـsitemap مضبوطة على العنوان ده.

لو ربطت دومين شخصي بعدين، استبدله في كل الملفات:
```
grep -rl 'drhossamsamy.github.io' . | xargs sed -i 's|https://drhossamsamy.github.io|https://your-domain.com|g'
```
وبعدها ارفع التعديل وضيف `CNAME` باسم الدومين.

## النشر — أسهل طريقتين

### 1) Netlify Drop (الأسرع: دقيقتين)
1. افتح https://app.netlify.com/drop
2. اسحب مجلد `hossam-site` كله على الصفحة.
3. الموقع هيطلع على عنوان زي `random-name.netlify.app` فورًا.
4. من Site settings → Change site name تختار اسم زي `hossamsamy`.
5. (اختياري) Domain management → Add custom domain لو عندك دومين.

### 2) GitHub Pages (مجاني ودائم وبدون حدود)
1. اعمل حساب على github.com.
2. New repository — الاسم `hossamsamy.github.io` (لازم يكون بنفس الشكل ده).
3. ارفع ملفات المجلد في الريبو (Add file → Upload files).
4. Settings → Pages → Source: `Deploy from a branch` → Branch: `main` / `root` → Save.
5. بعد دقيقة: `https://hossamsamy.github.io`.

### الدومين الشخصي (اختياري)
`hossamsamy.com` تقريبًا 10–15 دولار في السنة من Namecheap أو Cloudflare.
لو ربطته، العنوان يبقى `https://hossamsamy.com` وهو الأقوى في جوجل.

## عشان يظهر في جوجل
1. بعد النشر، افتح https://search.google.com/search-console وضيف الموقع (التحقق عن طريق DNS أو ملف HTML).
2. Submit sitemap: `sitemap.xml`.
3. اطلب فهرسة الصفحة من URL Inspection → Request indexing.
4. الأهم: لينكات خارجية باسمه — لينكد إن، القناة، أي مقال طبي — كلها تشير للموقع.
   من غير لينكات خارجية الصفحة بتتعرف ببطء أو مش بتظهر.

## إضافة مقال جديد
1. انسخ أي صفحة مقال لملف جديد في `articles/` مثلًا `articles/inventory-basics.html`.
2. في `index.html` (وفي `en/index.html`) شيل التعليق اللي حوالين `<ul class="article-list">` وضيف سطر:
```html
<li>
  <span class="date">ديسمبر 2026</span>
  <a href="articles/inventory-basics.html">عنوان المقال</a>
</li>
```
3. ضيف رابط المقال في `sitemap.xml`.

## هيكل الموقع
الصفحة الرئيسية = الاسم + المقالات. النبذة والخبرة والمهارات في صفحة `about.html` منفصلة، متوصلة من زرار "نبذة" في القائمة.

## إضافة مقال — الخطوات
1. انسخ `articles/article-template.html` لملف جديد، مثلًا `articles/inventory-basics.html`.
2. غيّر العنوان والوصف والتاريخ والمحتوى، وشيل `<meta name="robots" content="noindex, follow">` (التمبلت معمول noindex عشان ما يتفهرسش).
3. في `index.html` ضيف سطر جديد جوه `<ul class="article-list">`، وفي `en/index.html` ضيف المقابل له في نفس القسم:
```html
<li>
  <span class="date">ديسمبر 2026</span>
  <a href="articles/inventory-basics.html">عنوان المقال</a>
</li>
```
4. ضيف رابط المقال في `sitemap.xml`.
5. ارفع التعديل (أو قولي وأنا أرفعه).

## ملاحظات
- التواصل: الإيميل `thehoss251997@gmail.com` والرقم `+20 111 704 9852` (بموافقة د. حسام).
- اسم المستشفى مذكور بشكل عام ("قطاع الرعاية الصحية الحكومي — المنيا") بناءً على طلبه، ومفيش أي بيانات مرضى أو تفاصيل داخلية.
- الخطوط: IBM Plex Sans Arabic من Google Fonts، ولو مش متاحة بيستخدم خط النظام.

## إضافة مقال جديد — الطريقة الآلية (الأسهل)

الموقع فيه سكريبت بيولّد صفحات المقالات والأرشيف والـsitemap وبطاقات الرئيسية أوتوماتيك:

1. اعمل ملف JSON جديد في `build/content/` فيه: `slug`, `title`, `desc`, `excerpt`, `cat`, `order`, و`body` (HTML: `<p>` و`<h2>` و`<ul>`).
2. من داخل فولدر الموقع: `python3 build/build.py`
3. السكريبت بيعمل: صفحة المقال من التمبلت + تنويه طبي في الآخر + schema Article + ٣ مقالات مقترحة + صفحة `articles/index.html` بالتصنيفات + بطاقات الرئيسية (أحدث ٦) + `sitemap.xml`.
4. ارفع: `git add -A && git commit -m "..." && git push`

التصنيفات المتاحة: أدوية، صحة عامة، صحة الطفل، تحاليل، صيدلة ومخزون.

`order` أكبر = أحدث، وهو اللي بيحدد ترتيب المقالات في الرئيسية والأرشيف.
