"""Business Quarter: standalone Streamlit classroom simulator."""
import html
import pandas as pd
import streamlit as st
from engine import (Company, SCENARIOS, calculate, score_game, explain,
                    audit_report, demand_breakdown, money, STORAGE_COST_PER_UNIT)

st.set_page_config(page_title='Business Quarter · ООО «Модуль»', page_icon='🏭', layout='wide', initial_sidebar_state='collapsed')
st.markdown('''<style>
.block-container {max-width:1180px;padding-top:1.55rem;padding-bottom:3rem}
#MainMenu,footer {visibility:hidden}
h1,h2,h3 {color:#192f50;letter-spacing:-.025em}
.bq-kicker {font-size:.77rem;letter-spacing:.13em;color:#73839b;font-weight:800;text-transform:uppercase}
.bq-hero {padding:.25rem 0 1.1rem}
.bq-name {font-size:2.5rem;font-weight:850;line-height:1.16;color:#192f50;letter-spacing:-.04em}
.bq-sub {color:#73839b;margin-top:.35rem}
.bq-stat {border:1px solid #e1e9f4;padding:1.1rem 1.25rem;border-radius:20px;min-height:110px;background:white}
.bq-label {color:#7889a2;font-size:.81rem;font-weight:650}
.bq-value {font-size:1.45rem;font-weight:800;color:#1b3050;padding-top:.45rem;letter-spacing:-.025em}
.bq-event {border-radius:16px;background:#edf3ff;border:1px solid #dce8ff;padding:1rem 1.2rem;margin:.9rem 0 1.2rem;color:#263f61}
div[data-testid="stForm"] {border:1px solid #e1e9f4;border-radius:20px;padding:1.3rem;background:#fff}
div[data-testid="stTabs"] button {font-weight:650}
.stButton button[kind="primary"],div[data-testid="stFormSubmitButton"] button[kind="primary"] {border-radius:12px;min-height:46px}
[data-testid="stMetricValue"] {color:#172e50}
</style>''',unsafe_allow_html=True)

if 'company' not in st.session_state: st.session_state.company=Company()
if 'last_report' not in st.session_state: st.session_state.last_report=None
state=st.session_state.company
if st.session_state.pop('just_finished', False):
    st.toast('Квартал рассчитан. Результаты доступны во вкладке «Отчёт».', icon='✅')

left,right=st.columns([5,1.3],vertical_alignment='center')
with left:
    st.markdown('<div class="bq-hero"><div class="bq-kicker">Интерактивный учебный симулятор · ООО «Модуль»</div><div class="bq-name">Business Quarter <span style="font-size:.82rem;color:#7e91af">v1.0</span></div><div class="bq-sub">Управление мебельной фабрикой · четыре квартала · один игрок</div></div>',unsafe_allow_html=True)
with right:
    st.caption('Игра завершена' if state.quarter==4 else f'Квартал {state.quarter+1} из 4')
    if st.button('↻ Новая игра',use_container_width=True,help='Сбросить все решения и результаты'):
        st.session_state.company=Company(); st.session_state.last_report=None; st.rerun()

cols=st.columns(4,gap='small')
metrics=[('Денежные средства',money(state.cash)),('Деньги минус долг',money(state.cash-state.debt)),('Прибыль прошлого квартала',money(state.history[-1]['profit']) if state.history else '—'),('Запасы на складе',f'{state.stock} шт.')]
for col,(label,value) in zip(cols,metrics):
    with col:
        st.markdown(f'<div class="bq-stat"><div class="bq-label">{html.escape(label)}</div><div class="bq-value">{html.escape(value)}</div></div>',unsafe_allow_html=True)
if state.quarter<4:
    title,market,unit,news=SCENARIOS[state.quarter]
    st.markdown(f'<div class="bq-event"><b>Рыночная ситуация · {html.escape(title)}</b><div style="margin-top:5px">{html.escape(news)}</div></div>',unsafe_allow_html=True)
else:
    points,_=score_game(state)
    st.success(f'Финансовый год завершён. Итоговая оценка: {points} из 100 баллов.')

tab_decisions, tab_report, tab_history, tab_methods=st.tabs(['Решения','Отчёт','История','Методика'])

with tab_decisions:
    if state.quarter==4:
        st.info('Все четыре квартала завершены. Посмотрите результаты во вкладках «Отчёт» и «История».')
    else:
        st.subheader('Управленческие решения')
        st.caption('Выберите параметры следующего квартала и нажмите «Рассчитать и завершить квартал».')
        with st.form('quarter_form',border=True):
            c1,c2=st.columns(2,gap='large')
            with c1:
                st.markdown('**Цена продукции**')
                price=st.slider('Цена за письменный стол, ₽',1200,2400,1800,50,help='Более высокая цена снижает расчётный спрос.')
                st.markdown('**Производство**')
                production=st.slider('План выпуска, шт.',0,1000,650,50,help='Выпуск не может превышать мощность сотрудников.')
            with c2:
                st.markdown('**Маркетинг**')
                advertising=st.slider('Рекламный бюджет, ₽',0,200000,80000,10000,format='%d',help='Реклама повышает спрос, но увеличивает расходы.')
                st.markdown('**Персонал**')
                staff=st.slider('Количество сотрудников',2,10,8,1,help='Каждый сотрудник позволяет изготовить 100 столов за квартал и получает 50 000 ₽.')
            loan=st.selectbox('Новый кредит',options=[0,200000,400000],format_func=money,help='2% за квартал, максимум 800 000 ₽ общей задолженности.')
            with st.expander('Как эти решения влияют на результат?'):
                st.write('Цена влияет на спрос, реклама увеличивает потенциальные продажи. Производство ограничено численностью персонала и требует затрат на материалы. Непроданный товар остаётся на складе и стоит 100 ₽ за единицу в квартал. Кредит увеличивает деньги и долг, но не прибыль.')
            st.caption('Проверка мощности и бюджета выполняется после нажатия кнопки. Прогноз спроса заранее не раскрывается.')
            submit=st.form_submit_button('Рассчитать и завершить квартал',type='primary',use_container_width=True)
        if submit:
            try:
                ns,r=calculate(state,price,production,advertising,staff,int(loan))
                st.session_state.company=ns
                st.session_state.last_report=r['quarter']
                st.session_state.just_finished=True
                st.rerun()
            except ValueError as e:
                st.error(str(e))

with tab_report:
    if not state.history:
        st.info('Пока нет результатов. Рассчитайте первый квартал на вкладке «Решения».')
    else:
        r=state.history[-1]
        st.subheader(f'Результаты {r["quarter"]}-го квартала')
        c1,c2,c3,c4=st.columns(4)
        c1.metric('Выручка',money(r['revenue']))
        c2.metric('Чистая прибыль',money(r['profit']))
        c3.metric('Продано',f'{r["sold"]} шт.')
        c4.metric('Склад',f'{r["stock"]} шт.')
        st.markdown('#### Финансовые результаты')
        income=[('Выручка',r['revenue']),('Себестоимость проданных столов',-r['cogs']),('Оплата труда',-r['payroll']),('Реклама',-r['advertising']),('Постоянные расходы',-100000),('Хранение на складе',-r['storage_cost']),('Амортизация',-r['depreciation']),('Проценты',-r['interest']),('Прибыль до налога',r['pretax']),('Налог (условный)',-r['tax']),('Чистая прибыль',r['profit'])]
        st.dataframe(pd.DataFrame([{'Статья':k,'Сумма, ₽':round(v,2)} for k,v in income]),hide_index=True,use_container_width=True)
        b,c=st.columns(2)
        with b:
            st.markdown('#### Баланс')
            st.dataframe(pd.DataFrame([{'Статья':a,'Сумма, ₽':round(v,2)} for a,v in [('Денежные средства',r['cash']),('Оборудование',r['equipment']),('Товары на складе',r['stock_value']),('Активы всего',r['assets']),('Долг',r['debt']),('Собственный капитал',r['equity'])]]),hide_index=True,use_container_width=True)
        with c:
            st.markdown('#### Движение денежных средств')
            st.dataframe(pd.DataFrame([{'Статья':a,'Сумма, ₽':round(v,2)} for a,v in [('Деньги на начало',r['opening_cash']),('Кредит',r['loan']),('Выручка',r['revenue']),('Материалы',-r['material_payment']),('Зарплата',-r['payroll']),('Реклама',-r['advertising']),('Постоянные расходы',-100000),('Хранение',-r['storage_cost']),('Проценты',-r['interest']),('Налог',-r['tax']),('Деньги на конец',r['cash'])]]),hide_index=True,use_container_width=True)
        with st.expander('Почему получился такой результат? · Учебный разбор'):
            prev=state.history[-2] if len(state.history)>1 else None
            for paragraph in explain(r,prev): st.markdown(paragraph,unsafe_allow_html=True)
        with st.expander('Проверить расчёты · Автоматический аудит'):
            checks=audit_report(r)
            st.write(f'Проверено {sum(ok for _,ok in checks)} из {len(checks)} условий.')
            for name,ok in checks: st.write(('✅' if ok else '❌')+' '+name)
            st.caption('Арифметическая проверка не доказывает соответствие учебных коэффициентов реальным предприятиям.')
        if state.quarter==4:
            points,breakdown=score_game(state)
            st.markdown('### Итоги финансового года')
            st.metric('Результат',f'{points} / 100')
            st.dataframe(pd.DataFrame({'Критерий':['Прибыль','Ликвидность (за вычетом долга)','Эффективность продаж и склада','Долговая нагрузка'],'Баллы':list(breakdown),'Максимум':[40,30,20,10]}),hide_index=True,use_container_width=True)
            with st.expander('Итоговый обучающий разбор года'):
                for i,rec in enumerate(state.history):
                    st.markdown(f'**Квартал {rec["quarter"]}: {rec["title"]}**')
                    for p in explain(rec,state.history[i-1] if i else None):st.markdown(p,unsafe_allow_html=True)

with tab_history:
    if not state.history:
        st.info('История появится после завершения первого квартала.')
    else:
        st.subheader('История управления')
        rows=[{'Квартал':str(r['quarter']),'Цена, ₽':r['price'],'Выпуск, шт.':r['production'],'Продажи, шт.':r['sold'],'Склад, шт.':r['stock'],'Реклама, ₽':r['advertising'],'Сотрудники':r['staff'],'Кредит, ₽':r['loan'],'Выручка, ₽':r['revenue'],'Прибыль, ₽':r['profit'],'Деньги, ₽':r['cash']} for r in state.history]
        df=pd.DataFrame(rows)
        st.dataframe(df,hide_index=True,use_container_width=True)
        chart=df.set_index('Квартал')[['Выручка, ₽','Прибыль, ₽']]
        st.line_chart(chart)
        st.caption('График показывает фактические результаты принятых решений, а не случайный прогноз.')

with tab_methods:
    st.subheader('Методика расчётов')
    st.warning('Все ставки и коэффициенты — условные параметры учебной модели. Это не финансовый прогноз реальной фабрики.')
    with st.expander('Спрос и продажи',expanded=True):
        st.latex(r'D=\max(0,\operatorname{round}(650M(1-1.2(P-1800)/1800)+0.8A/1000))')
        st.write('Рынок M по кварталам: 1,0 → 0,8 → 0,8 → 1,1. Продажи = минимум из спроса и доступного товара.')
    with st.expander('Производство и склад'):
        st.write('Мощность = минимум(сотрудники × 100, 1100). Склад на конец = склад на начало + выпуск − продажи. Стоимость хранения = остаток на складе × 100 ₽ за квартал. Для себестоимости продаж используется средневзвешенная стоимость материалов.')
    with st.expander('Прибыль и денежные потоки'):
        st.write('Выручка = продано × цена. Прибыль до налога = выручка − себестоимость продаж − зарплаты − реклама − 100 000 ₽ постоянных расходов − хранение − амортизация − проценты. Игровой налог: 20% положительной прибыли до налога.')
        st.write('Деньги на конец = деньги на начало + новый кредит + выручка − оплата всех материалов − зарплаты − реклама − постоянные расходы − хранение − проценты − налог. Амортизация не требует отдельной денежной выплаты.')
    with st.expander('Кредит, ограничения и итоговая оценка'):
        st.write('Кредит: 0 / 200 000 / 400 000 ₽; суммарный долг не выше 800 000 ₽. Проценты — 2% в квартал. Основной долг за четыре квартала не возвращается. Оценка: прибыль 40, чистые деньги 30, продажи и склад 20, задолженность 10.')
    st.caption('Модель детерминирована. Повторение одних и тех же решений в одинаковом состоянии даёт тот же результат.')
