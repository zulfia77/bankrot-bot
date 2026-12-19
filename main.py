import os
import asyncio
from pymaxbot import Bot, Dispatcher, types

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher(bot)

STEPS = [
    (1, "Паспорт", False, "Фото всех заполненных страниц + файл с Госуслуг. Где: Госуслуги → Документы → Паспорт."),
    (2, "ИНН", False, "Госуслуги → Документы → ИНН."),
    (3, "СНИЛС", False, "Госуслуги → Документы → СНИЛС."),
    (4, "Трудовая книжка", False, "Госуслуги → Справки → Трудовая книжка / выписка из ЭТК."),
    (5, "Свидетельство о браке / расторжении", True, "Если есть. Госуслуги / ЗАГС."),
    (6, "Свидетельства о рождении детей", True, "Если есть."),
    (7, "Брачный договор", True, "Если есть."),
    (8, "Справка о судимости", False, "Госуслуги → Справка об отсутствии судимости (до 30 дней)."),
    (9, "Доходы за 3 года (2-НДФЛ)", False, "Госуслуги → Доходы и налоги → 2-НДФЛ."),
    (10, "ИЛС (стаж и начисления)", False, "Госуслуги → Пенсии и пособия → Извещение о состоянии лицевого счёта."),
    (11, "Банки: договоры, остаток, задолженность", False, "Личный кабинет банка."),
    (12, "Счёт цифрового рубля", True, "Ваш банк; если не открывался — интернет-приёмная Банка России (или «нет»)."),
    (13, "Банковские счета и выписки", False, "nalog.gov.ru → Профиль → Сведения → Счета → Сформировать сведения → PDF (нужна ЭП из ЛК)."),
    (14, "Задолженность по налогам", False, "nalog.gov.ru → Единый налоговый счёт → запрос справки → PDF."),
    (15, "Отчёты БКИ", False, "nbki.ru → ЛК → Госуслуги → заказать отчёт → PDF (2 раза в год бесплатно)."),
    (16, "Транспорт", False, "Госуслуги → Авто. Права. Транспорт → Сокращённая выписка."),
    (17, "Недвижимость (ЕГРН)", False, "Госуслуги → Справки и выписки → Недвижимость → Онлайн-выписка."),
    (18, "Справка об отсутствии ИП", False, "egrul.nalog.ru → ИНН → PDF (не ранее 5 рабочих дней до подачи)."),
    (19, "Договор и согласие на обработку ПД", False, "Подписанные (Госключ/скан)."),
    (20, "Список долгов", False, "Напишите одним сообщением обо всех долгах: банки и МФО — кому и сколько; ЖКХ — УК/ТСЖ, сумма, период; налоги, штрафы, расписки, алименты, поручительства, другие долги; когда образовались; почему (болезнь, потеря работы, снижение дохода и др.). Укажите всё, что вспомните. Если суммы неизвестны — примерные."),
]

user_state = {}

@dp.message()
async def handler(msg: types.Message):
    uid = msg.from_.id
    text = (msg.text or "").lower()
    if uid not in user_state:
        user_state[uid] = 0
        lst = "Документы на банкротство.\n\n" + "\n".join([f"{n}. {name}" + (" (если есть)" if opt else "") for n, name, opt, _ in STEPS])
        await msg.answer(lst)
        await send_step(uid, 0)
        return
    idx = user_state[uid]
    n, name, opt, hint = STEPS[idx]
    if idx == 19:
        if msg.text:
            await msg.answer("Спасибо, сохранил.")
            await finish(uid)
        else:
            await msg.answer("Нужен текст, не файл.")
        return
    if msg.attachments:
        await msg.answer("Принято!")
        await next_step(uid)
        return
    if text in ("нет", "нету") and opt:
        await msg.answer("Ок.")
        await next_step(uid)
        return
    if "не могу" in text or "где" in text:
        await msg.answer(hint)
        return
    await msg.answer(f"Жду: {name}")

async def send_step(uid, idx):
    n, name, opt, hint = STEPS[idx]
    await bot.send_message(uid, f"{n}/20. {name}\n\n{hint}")

async def next_step(uid):
    idx = user_state.get(uid, 0) + 1
    if idx >= len(STEPS):
        await finish(uid)
        return
    user_state[uid] = idx
    await send_step(uid, idx)

async def finish(uid):
    await bot.send_message(uid, "Сбор завершён. Спасибо! Юрист свяжется с вами.")
    user_state.pop(uid, None)

async def main():
    await dp.start_polling()

if __name__ == "__main__":
    asyncio.run(main())
