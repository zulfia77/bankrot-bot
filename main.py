import os
import asyncio
from maxapi import Bot, Dispatcher
from maxapi.filters.command import CommandStart
from maxapi.types import BotStarted, MessageCreated

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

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

def list_text():
    lines = ["Документы на банкротство.\n"]
    for n, name, opt, _ in STEPS:
        lines.append(f"{n}. {name}" + (" (если есть)" if opt else ""))
    return "\n".join(lines)

def get_uid(event):
    msg = getattr(event, "message", None)
    if msg and getattr(msg, "recipient", None):
        return msg.recipient.chat_id
    return getattr(event, "chat_id", None)

async def send_step(uid, idx):
    n, name, opt, hint = STEPS[idx]
    await bot.send_message(chat_id=uid, text=f"{n}/20. {name}\n\n{hint}")

async def start_flow(uid):
    user_state[uid] = 0
    await bot.send_message(chat_id=uid, text=list_text())
    await send_step(uid, 0)

@dp.bot_started()
async def on_bot_started(event: BotStarted):
    await start_flow(event.chat_id)

@dp.message_created(CommandStart())
async def on_cmd_start(event: MessageCreated):
    uid = get_uid(event)
    await start_flow(uid)

@dp.message_created()
async def on_message(event: MessageCreated):
    uid = get_uid(event)
    body = getattr(event.message, "body", None)
    text = (getattr(body, "text", None) or "").lower()
    attachments = getattr(body, "attachments", None) or []

    if uid not in user_state:
        await start_flow(uid)
        return

    idx = user_state[uid]
    n, name, opt, hint = STEPS[idx]

    if idx == 19:
        if text:
            await bot.send_message(chat_id=uid, text="Спасибо, сохранил.")
            user_state.pop(uid, None)
            await bot.send_message(chat_id=uid, text="Сбор завершён. Спасибо! Юрист свяжется с вами.")
        else:
            await bot.send_message(chat_id=uid, text="Нужен текст, не файл.")
        return

    if attachments:
        await bot.send_message(chat_id=uid, text="Принято!")
        nxt = idx + 1
        if nxt >= len(STEPS):
            user_state.pop(uid, None)
            await bot.send_message(chat_id=uid, text="Сбор завершён. Спасибо! Юрист свяжется с вами.")
        else:
            user_state[uid] = nxt
            await send_step(uid, nxt)
        return

    if text in ("нет", "нету", "отсутствует") and opt:
        await bot.send_message(chat_id=uid, text="Ок.")
        nxt = idx + 1
        if nxt >= len(STEPS):
            user_state.pop(uid, None)
            await bot.send_message(chat_id=uid, text="Сбор завершён. Спасибо! Юрист свяжется с вами.")
        else:
            user_state[uid] = nxt
            await send_step(uid, nxt)
        return

    if "не могу" in text or "где" in text or "получить" in text:
        await bot.send_message(chat_id=uid, text=hint)
        return

    await bot.send_message(chat_id=uid, text=f"Жду: {name}")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
