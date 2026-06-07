# monitor_limit_up_callback_two_stage.py
# MiniQMT 涨停监控：callback版，只打印，不下单
# 1）检测到涨停，打印一次
# 2）涨停且封单金额达标，再打印一次

from xtquant import xtdata
import datetime
import time


# ============================================================
# 配置区
# ============================================================

STOCK_LIST = [
    "600000.SH",
    "000001.SZ",
]

# 封单金额阈值（元）
MIN_SEAL_AMOUNT = 30_000_000


# ============================================================
# 状态区
# ============================================================

# 已经触发过涨停提示
limit_up_printed_stocks = set()

# 已经触发过封单提示
seal_signal_printed_stocks = set()


# ============================================================
# 工具函数
# ============================================================

def now_str():
    return datetime.datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S.%f"
    )


def is_trade_time():
    now = datetime.datetime.now().time()

    return (
        datetime.time(9, 30) <= now <= datetime.time(11, 30)
        or
        datetime.time(13, 0) <= now <= datetime.time(14, 50)
    )


def get_list_value(value, index=0, default=0):
    try:
        if value and len(value) > index:
            return value[index]
    except Exception:
        pass

    return default


def print_signal(
    title,
    code,
    last_price,
    high_limit,
    buy1_price,
    buy1_vol,
    seal_amount,
    receive_ts
):
    print()

    print("╔" + "═" * 80 + "╗")
    print(f"║ {title:<78} ║")
    print("╠" + "═" * 80 + "╣")

    print(f"║ 股票代码      : {code:<63} ║")
    print(f"║ 本地时间      : {now_str():<63} ║")
    print(f"║ receive_ts    : {receive_ts:<63.6f} ║")
    print(f"║ 最新价        : {str(last_price):<63} ║")
    print(f"║ 涨停价        : {str(high_limit):<63} ║")
    print(f"║ 买一价        : {str(buy1_price):<63} ║")
    print(f"║ 买一量        : {str(buy1_vol):<63} ║")
    print(f"║ 封单金额估算  : {seal_amount:,.0f} 元")

    print("╚" + "═" * 80 + "╝")
    print()


# ============================================================
# 核心逻辑
# ============================================================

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

    seal_amount = 0

    if buy1_price and buy1_vol:
        seal_amount = buy1_price * buy1_vol

    is_limit_up = last_price >= high_limit

    is_buy1_limit = (
        buy1_price > 0
        and buy1_price >= high_limit
    )

    has_big_seal = (
        seal_amount >= MIN_SEAL_AMOUNT
    )

    # ========================================================
    # 阶段1：首次涨停
    # ========================================================

    if (
        is_limit_up
        and code not in limit_up_printed_stocks
    ):
        print_signal(
            title="【阶段1】检测到涨停",
            code=code,
            last_price=last_price,
            high_limit=high_limit,
            buy1_price=buy1_price,
            buy1_vol=buy1_vol,
            seal_amount=seal_amount,
            receive_ts=receive_ts
        )

        limit_up_printed_stocks.add(code)

    # ========================================================
    # 阶段2：封单达标
    # ========================================================

    if (
        is_limit_up
        and is_buy1_limit
        and has_big_seal
        and code not in seal_signal_printed_stocks
    ):
        print_signal(
            title=f"【阶段2】封单达标（>{MIN_SEAL_AMOUNT:,.0f}元）",
            code=code,
            last_price=last_price,
            high_limit=high_limit,
            buy1_price=buy1_price,
            buy1_vol=buy1_vol,
            seal_amount=seal_amount,
            receive_ts=receive_ts
        )

        seal_signal_printed_stocks.add(code)


# ============================================================
# 行情回调
# ============================================================

def on_quote_callback(data):

    if not data:
        return

    for code, tick in data.items():

        if tick:
            handle_tick(code, tick)


# ============================================================
# 主程序
# ============================================================

def main():

    print(f"[{now_str()}] 开始订阅实时Tick行情")

    for code in STOCK_LIST:

        xtdata.subscribe_quote(
            stock_code=code,
            period="tick",
            count=-1,
            callback=on_quote_callback
        )

        print(
            f"[{now_str()}] 已订阅 {code}"
        )

    print()
    print("===================================================")
    print("监控启动成功")
    print("模式：仅打印信号，不下单")
    print("退出：Ctrl + C")
    print("===================================================")
    print()

    try:

        while True:
            time.sleep(1)

    except KeyboardInterrupt:

        print()
        print("===================================================")
        print(f"[{now_str()}] 收到 Ctrl+C")
        print("程序退出")
        print("===================================================")


if __name__ == "__main__":
    main()