# monitor_limit_up_callback_two_stage.py
# MiniQMT 涨停监控：callback版，只打印，不下单
# 1）检测到涨停，打印一次
# 2）涨停且封单金额达标，再打印一次

from xtquant import xtdata
import datetime
import time
import threading


# ========== 配置区 ==========

STOCK_LIST = [
    "600000.SH",
    "000001.SZ",
]

MIN_SEAL_AMOUNT = 30_000_000  # 最小封单金额：3000万


# ========== 状态区 ==========

limit_up_printed_stocks = set()
seal_signal_printed_stocks = set()


# ========== 工具函数 ==========

def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")


def is_trade_time():
    now = datetime.datetime.now().time()
    return (
        datetime.time(9, 30) <= now <= datetime.time(11, 30)
        or datetime.time(13, 0) <= now <= datetime.time(14, 50)
    )


def get_list_value(value, index=0, default=0):
    try:
        if value is not None and len(value) > index:
            return value[index]
    except Exception:
        pass
    return default


def print_signal(title, code, last_price, high_limit, buy1_price, buy1_vol, seal_amount, receive_ts):
    print()
    print("┌" + "─" * 72 + "┐")
    print(f"│ {title:<70} │")
    print("├" + "─" * 72 + "┤")
    print(f"│ 股票代码       : {code:<55} │")
    print(f"│ 本地时间       : {now_str():<55} │")
    print(f"│ receive_ts     : {receive_ts:<55.6f} │")
    print(f"│ 最新价         : {last_price:<55} │")
    print(f"│ 涨停价         : {high_limit:<55} │")
    print(f"│ 买一价         : {buy1_price:<55} │")
    print(f"│ 买一量         : {buy1_vol:<55} │")
    print(f"│ 封单金额估算   : {seal_amount:>20,.0f} 元{'':<31}│")
    print("└" + "─" * 72 + "┘")
    print()


# ========== 核心处理 ==========

def handle_tick(code, tick):
    if not is_trade_time():
        return

    receive_ts = time.time()

    last_price = tick.get("lastPrice")
    high_limit = tick.get("highLimit")

    bid_price = tick.get("bidPrice", [])
    bid_vol = tick.get("bidVol", [])

    buy1_price = get_list_value(bid_price, 0)
    buy1_vol = get_list_value(bid_vol, 0)

    if not last_price or not high_limit:
        return

    seal_amount = buy1_price * buy1_vol if buy1_price and buy1_vol else 0

    is_limit_up = last_price >= high_limit
    is_buy1_limit = buy1_price >= high_limit if buy1_price else False
    has_big_seal = seal_amount >= MIN_SEAL_AMOUNT

    # 第一阶段：只要检测到涨停，打印一次
    if is_limit_up and code not in limit_up_printed_stocks:
        print_signal(
            title="【阶段1】检测到涨停",
            code=code,
            last_price=last_price,
            high_limit=high_limit,
            buy1_price=buy1_price,
            buy1_vol=buy1_vol,
            seal_amount=seal_amount,
            receive_ts=receive_ts,
        )
        limit_up_printed_stocks.add(code)

    # 第二阶段：涨停 + 买一价为涨停价 + 封单金额达标，打印一次
    if (
        is_limit_up
        and is_buy1_limit
        and has_big_seal
        and code not in seal_signal_printed_stocks
    ):
        print_signal(
            title=f"【阶段2】涨停封单达标，封单 >= {MIN_SEAL_AMOUNT:,.0f} 元",
            code=code,
            last_price=last_price,
            high_limit=high_limit,
            buy1_price=buy1_price,
            buy1_vol=buy1_vol,
            seal_amount=seal_amount,
            receive_ts=receive_ts,
        )
        seal_signal_printed_stocks.add(code)


# ========== 行情回调 ==========

def on_quote_callback(data):
    if not data:
        return

    for code, tick in data.items():
        if tick:
            handle_tick(code, tick)


# ========== 主程序 ==========

def main():
    print(f"[{now_str()}] 开始订阅实时 tick 行情...")

    for code in STOCK_LIST:
        xtdata.subscribe_quote(
            stock_code=code,
            period="tick",
            count=-1,
            callback=on_quote_callback
        )
        print(f"[{now_str()}] 已订阅：{code}")

    print(f"[{now_str()}] 订阅完成，当前仅打印信号，不会下单。")
    print(f"[{now_str()}] 开始监听行情...")

    threading.Event().wait()


if __name__ == "__main__":
    main()
