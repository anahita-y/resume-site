\# سایت ثبت رزومه



سامانه‌ی ثبت رزومه برای انجمن علمی هوش مصنوعی و اینترنت اشیا، دانشگاه شهرکرد.

کاربر فرم را پر می‌کند و رزومه به‌صورت PDF ساخته می‌شود (Django + XeLaTeX).



\## اجرا

1\. نصب XeLaTeX (MiKTeX یا TeX Live)

2\. pip install -r requirements.txt

3\. python manage.py migrate

4\. python manage.py runserver



\## قالب لاتک و فونت‌ها

قالب PDF بر پایه‌ی راهنمای فارسی لاتک استاد علیرضا جهانبخشی ساخته شده است:

https://github.com/Alireza-Jahanbakhshi/persian-latex-guide-and-examples

فونت XB Zar از همان مخزن گرفته شده و فونت Vazirmatn هم در پروژه هست.

