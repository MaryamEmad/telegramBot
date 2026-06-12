import os
import re
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from amazon_paapi import AmazonAPI

# 1. تكوين البيانات السرية (استبدليها ببياناتك)
TOKEN = "8968252815:AAFnVnFbrMEU9Qa1xMhckPLtUJmKYoMNxgE"
CHANNEL_ID = "@amazon3almashy"

AMAZON_ACCESS_KEY = "amzn1.application-oa2-client.18aa18e03c784340bb523e086c08c083"
AMAZON_SECRET_KEY = "amzn1.oa2-cs.v1.58e6221c77a0075ecb6e6211a3495c24b4411331da06da6fa597eba1be7c3458"
AMAZON_PARTNER_TAG = "3lmashi-21"
AMAZON_COUNTRY = "EGP" 

# إعداد الـ Amazon API رسميًا
amazon = AmazonAPI(AMAZON_ACCESS_KEY, AMAZON_SECRET_KEY, AMAZON_PARTNER_TAG, AMAZON_COUNTRY)

# دالة لاستخراج الـ ASIN (كود المنتج) من رابط أمازون
def extract_asin(url):
    match = re.search(r"/[dp|gp/product]+\/([A-Z0-9]{10})", url)
    if match:
        return match.group(1)
    return None

# الدالة الأساسية لاستقبال الروابط وتنسيق البوست
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    
    # التأكد إن الرسالة تحتوي على رابط أمازون
    if "amazon" in user_text or "amzn" in user_text:
        asin = extract_asin(user_text)
        
        if not asin:
            await update.message.reply_text("❌ لم أتمكن من استخراج كود المنتج (ASIN) من الرابط.")
            return
            
        await update.message.reply_text("🔄 جاري سحب بيانات المنتج من أمازون وتحضير البوست...")
        
        try:
            # سحب البيانات عبر الـ API الرسمي
            search_result = amazon.get_items(item_ids=[asin])
            item = search_result[0]
            
            title = item.item_info.title.display_value
            image_url = item.images.primary.large.url
            affiliate_url = item.detail_page_url # رابط الأفلييت الجاهز
            
            # --- جزء حساب الأسعار والخصومات ---
            # جلب السعر الحالي (اللي عليه العرض)
            current_price_obj = item.offers.listings[0].price
            current_price_amount = current_price_obj.amount
            current_price_display = current_price_obj.display_amount
            
            # محاولة جلب السعر الأصلي قبل الخصم (لو متوفر)
            list_price_display = None
            discount_percentage = 0
            
            try:
                # الـ API بيوفر السعر الأصلي في كائن الـ savings لو فيه خصم
                savings_obj = item.offers.listings[0].price.savings
                if savings_obj and savings_obj.amount > 0:
                    # حساب السعر الأصلي = السعر الحالي + قيمة التوفير
                    list_price_amount = current_price_amount + savings_obj.amount
                    # حساب نسبة الخصم
                    discount_percentage = int((savings_obj.amount / list_price_amount) * 100)
                    
                    # تنسيق شكل السعر الأصلي (مثال: 250 ج)
                    # بنشيل أي أصفار زيادة ونضيف العملة بشكل شيك
                    currency = "ج" if AMAZON_COUNTRY == "EGP" else current_price_obj.currency
                    list_price_display = f"{int(list_price_amount)} {currency}"
            except:
                pass # لو مفيش سعر أصلي أو حصلت مشكلة هيكمل عادي بالسعر الحالي فقط
            
            # صياغة سطر السعر بناءً على وجود الخصم
            if list_price_display and discount_percentage > 0:
                price_text = f"🔥 **السعر:** {current_price_display} بدلاً من ~~{list_price_display}~~ (خصم {discount_percentage}%)"
            else:
                price_text = f"💰 **السعر:** {current_price_display}"
            # ----------------------------------
            
            # تنسيق نص البوست النهائي
            post_text = (
                f"✨ **عرض جديد ومميز لحقوا قبل النفاد!** ✨\n\n"
                f"📦 **المنتج:** {title[:100]}...\n\n"
                f"{price_text}\n\n"
                f"🔗 **اطلب من هنا:**\n{affiliate_url}"
            )
            
            # نشر البوست بالصورة في قناة التليجرام
            await context.bot.send_photo(chat_id=CHANNEL_ID, photo=image_url, caption=post_text, parse_mode="Markdown")
            await update.message.reply_text("✅ تم نشر البوست بنجاح في القناة!")
            
        except Exception as e:
            await update.message.reply_text(f"❌ حدث خطأ أثناء جلب البيانات: {str(e)}")
    else:
        await update.message.reply_text("👋 أهلاً بك! من فضلك أرسل رابط منتج من أمازون فقط وسأقوم بنشره تلقائياً.")

def main():
    # تشغيل البوت ومراقبة الرسائل
    application = Application.builder().token(TOKEN).build()
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.run_polling()

if __name__ == "__main__":
    main()