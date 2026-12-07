from dataclasses import dataclass, field

# Business Quarter: учебная модель. Все ставки, сценарии и коэффициенты условные.
SCENARIOS = [
    ('Выход на рынок', 1.0, 550, 'Рынок стабилен. Выберите стартовую стратегию.'),
    ('Снижение спроса', .8, 550, 'Активность покупателей упала на 20% относительно базового рынка.'),
    ('Рост цен на сырьё', .8, 632.5, 'Спрос всё ещё низкий. Материалы для новых столов подорожали на 15%.'),
    ('Восстановление рынка', 1.1, 632.5, 'Спрос восстановился и стал на 10% выше базового.'),
]
BASE_DEMAND, BASE_PRICE, ELASTICITY = 650, 1800, 1.2
STORAGE_COST_PER_UNIT = 100  # ₽ за каждый стол на складе в конце квартала

@dataclass
class Company:
    quarter: int = 0
    cash: float = 1_500_000
    equipment: float = 600_000
    equity: float = 2_100_000
    debt: float = 0
    stock: int = 0
    stock_value: float = 0
    history: list = field(default_factory=list)

def money(x): return f'{x:,.0f}'.replace(',', ' ')+' ₽'

def demand_breakdown(price, ads, market):
    price_term = BASE_DEMAND*market*(-ELASTICITY*(price-BASE_PRICE)/BASE_PRICE)
    ad_term = ads/1000*.8
    market_base = BASE_DEMAND*market
    return price_term, ad_term, market_base, max(0,round(market_base+price_term+ad_term))

def calculate(state, price, production, advertising, staff, loan):
    if state.quarter not in range(4): raise ValueError('Игра уже завершена.')
    title, market, unit_cost, news = SCENARIOS[state.quarter]
    capacity = min(staff*100,1100)
    errors=[]
    if not (1200 <= price <= 2400 and price % 50 == 0): errors.append('Цена должна быть от 1 200 до 2 400 ₽ с шагом 50 ₽.')
    if not (0 <= production <= 1000 and production % 50 == 0): errors.append('План выпуска должен быть от 0 до 1 000 с шагом 50.')
    if not (0 <= advertising <= 200_000 and advertising % 10_000 == 0): errors.append('Реклама должна быть от 0 до 200 000 ₽ с шагом 10 000 ₽.')
    if not (2 <= staff <= 10 and isinstance(staff,int)): errors.append('Сотрудников должно быть от 2 до 10.')
    if loan not in (0,200_000,400_000): errors.append('Кредит: 0, 200 000 или 400 000 ₽.')
    if production>capacity: errors.append(f'Нельзя произвести {production} столов: мощность с {staff} сотрудниками — {capacity}.')
    if state.debt+loan>800_000: errors.append('Совокупный кредит превышает лимит 800 000 ₽.')
    interest = (state.debt+loan)*.02
    material_payment=production*unit_cost
    payroll=staff*50_000
    cash_out_before_sales = material_payment + payroll + advertising + 100_000 + interest
    if state.cash+loan+1e-8<cash_out_before_sales:
        errors.append('Недостаточно денег на обязательные расходы до поступления выручки. Нужно '+money(cash_out_before_sales)+'.')
    if errors: raise ValueError('\n'.join(errors))
    price_term, ad_term, market_base, demand = demand_breakdown(price,advertising,market)
    available=state.stock+production
    sold=min(available,demand)
    cost_pool=state.stock_value+material_payment
    avg_cost=cost_pool/available if available else 0
    cogs=avg_cost*sold
    inventory=cost_pool-cogs
    stock=available-sold
    storage_cost=stock*STORAGE_COST_PER_UNIT
    revenue=price*sold
    depreciation=min(30_000,state.equipment)
    pretax=revenue-cogs-payroll-advertising-100_000-depreciation-interest-storage_cost
    tax=max(0,pretax)*.20
    profit=pretax-tax
    operating_cash=revenue-material_payment-payroll-advertising-100_000-interest-tax-storage_cost
    cash=state.cash+loan+operating_cash
    equipment=state.equipment-depreciation
    debt=state.debt+loan
    equity=state.equity+profit
    assets=cash+equipment+inventory
    assert abs(assets-debt-equity)<1e-6, 'Не сходится баланс'
    assert cash >= -1e-6, 'Отрицательные деньги'
    row=dict(quarter=state.quarter+1,title=title,market=market,unit_cost=unit_cost,price=price,production=production,advertising=advertising,staff=staff,loan=loan,capacity=capacity,demand=demand,sold=sold,old_stock=state.stock,opening_stock_value=state.stock_value,stock=stock,storage_cost=storage_cost,avg_cost=avg_cost,stock_value=inventory,opening_cash=state.cash,cash=cash,debt=debt,equity=equity,equipment=equipment,assets=assets,material_payment=material_payment,cogs=cogs,payroll=payroll,interest=interest,depreciation=depreciation,revenue=revenue,pretax=pretax,tax=tax,profit=profit,operating_cash=operating_cash,price_term=price_term,ad_term=ad_term,market_base=market_base)
    next_state=Company(state.quarter+1,cash,equipment,equity,debt,stock,inventory,state.history+[row])
    return next_state,row

def signed(x, units=' шт.'):
    return ('+' if x>=0 else '−')+f'{abs(x):,.0f}'.replace(',',' ')+units

def explain(r, prev):
    texts=[]
    baseline=BASE_DEMAND*r['market']
    texts.append(f"<b>Спрос — {r['demand']} шт.</b> Внешний рынок сформировал базу {baseline:.0f} шт. Цена {money(r['price'])} изменила прогноз на {signed(r['price_term'])}, а реклама {money(r['advertising'])} добавила {signed(r['ad_term'])}. Это составляющие учебной формулы, а не реальные измерения спроса.")
    if r['sold']<r['demand']:
        texts.append(f"<b>Продажи ограничены наличием товара.</b> Покупатели хотели приобрести {r['demand']} шт., но в распоряжении фабрики было {r['old_stock']+r['production']} шт. Поэтому продано {r['sold']} шт.; потенциально неудовлетворённый спрос — {r['demand']-r['sold']} шт.")
    elif r['stock']>0:
        texts.append(f"<b>Остался склад: {r['stock']} шт.</b> Стоимость материалов {money(r['stock_value'])} остаётся в активах. За хранение остатка начислено {money(r['storage_cost'])}: это расход и выплата текущего квартала, поэтому избыточный выпуск становится дороже.")
    else:
        texts.append('<b>Склад пуст.</b> Количество доступных столов совпало с продажами и не превысило спрос.')
    texts.append(f"<b>Выручка {money(r['revenue'])}</b> = {r['sold']} проданных столов × {money(r['price'])} за стол. Производство само по себе выручку не создаёт.")
    texts.append(f"<b>Почему такая прибыль?</b> Из выручки вычитаются себестоимость проданных столов {money(r['cogs'])}, зарплата {money(r['payroll'])}, реклама {money(r['advertising'])}, постоянные расходы {money(100000)}, хранение {money(r['storage_cost'])}, амортизация {money(r['depreciation'])}, проценты {money(r['interest'])} и игровой налог {money(r['tax'])}. Итого чистая прибыль: <b>{money(r['profit'])}</b>.")
    texts.append(f"<b>Почему деньги отличаются от прибыли?</b> Денежный остаток изменился на {money(r['cash']-r['opening_cash'])}. На все произведённые столы потрачено {money(r['material_payment'])}, на хранение — {money(r['storage_cost'])}, но в расходах на проданные изделия отражено {money(r['cogs'])}. Кредит {money(r['loan'])} увеличивает деньги и долг, но не прибыль; амортизация {money(r['depreciation'])} уменьшает прибыль, но не требует текущей выплаты.")
    texts.append(f"<b>Персонал и мощность.</b> {r['staff']} сотрудников обеспечили предел {r['capacity']} шт. Зарплата составила {money(r['payroll'])} вне зависимости от того, удалось ли продать весь выпуск.")
    if prev:
        diff=r['profit']-prev['profit']
        texts.append(f"<b>Сравнение с предыдущим кварталом.</b> Прибыль изменилась на {signed(diff,' ₽')}. Изменения могли одновременно возникнуть из-за цены, спроса, производства и расходов: сравнение не приписывает весь эффект одному решению.")
    return texts

def score_game(state):
    total_profit=sum(x['profit'] for x in state.history)
    total_prod=sum(x['production'] for x in state.history)
    total_sold=sum(x['sold'] for x in state.history)
    profit_points=max(0,min(40,round(20+total_profit/50000)))
    # Заёмные средства не считаем собственным финансовым результатом.
    net_cash=state.cash-state.debt
    liquidity_points=max(0,min(30,round(15+(net_cash-1_500_000)/50000)))
    # Склад штрафуется отдельно, даже если за год было много продаж.
    sell_through=total_sold/max(1,total_prod)
    stock_points=round(10*sell_through)+round(10*(1-min(1,state.stock/200)))
    debt_points=max(0,min(10,round(10*(1-state.debt/800000))))
    return profit_points+liquidity_points+stock_points+debt_points, (profit_points,liquidity_points,stock_points,debt_points)

def audit_report(r):
    """Independent arithmetic invariants for the recorded quarter; no random data."""
    checks = [
      ('Продажи не превышают спрос', r['sold'] <= r['demand']),
      ('Продажи не превышают доступный товар', r['sold'] <= r['old_stock'] + r['production']),
      ('Склад: начало + выпуск − продажи', r['stock'] == r['old_stock'] + r['production'] - r['sold']),
      ('Мощность производства соблюдена', r['production'] <= r['capacity']),
      ('Выручка = цена × количество продаж', abs(r['revenue'] - r['price'] * r['sold']) < .001),
      ('Склад + себестоимость продаж = стоимость материалов', abs(r['stock_value'] + r['cogs'] - (r['material_payment'] + r.get('opening_stock_value',0))) < .001),
      ('Хранение = остаток на складе × тариф', abs(r['storage_cost'] - r['stock'] * STORAGE_COST_PER_UNIT) < .001),
      ('Чистая прибыль = прибыль до налога − налог', abs(r['profit'] - (r['pretax'] - r['tax'])) < .001),
      ('Прибыль до налога учитывает все статьи', abs(r['pretax'] - (r['revenue']-r['cogs']-r['payroll']-r['advertising']-100_000-r['depreciation']-r['interest']-r['storage_cost'])) < .001),
      ('Операционный поток учитывает хранение', abs(r['operating_cash']-(r['revenue']-r['material_payment']-r['payroll']-r['advertising']-100_000-r['interest']-r['tax']-r['storage_cost'])) < .001),
      ('Денежный остаток = начало + кредит + операционный поток', abs(r['cash']-(r['opening_cash']+r['loan']+r['operating_cash'])) < .001),
      ('Активы = деньги + оборудование + склад', abs(r['assets']-(r['cash']+r['equipment']+r['stock_value'])) < .001),
      ('Баланс: активы = долг + капитал', abs(r['assets']-r['debt']-r['equity']) < .001),
      ('Денежные средства неотрицательные', r['cash'] >= -.001),
    ]
    return checks

