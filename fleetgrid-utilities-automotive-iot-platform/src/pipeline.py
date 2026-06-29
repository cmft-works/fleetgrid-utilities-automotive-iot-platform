from pathlib import Path
import csv, json, random
from datetime import date, datetime, timedelta
import pandas as pd
from quality_engine import validate_contract, write_quality_outputs

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / 'data' / 'landing'
OUT = BASE / 'outputs'
DATA.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
CONFIG = json.loads((BASE / 'domain_config.json').read_text())
DOMAIN = CONFIG['domain']
CONTRACT_NAME = CONFIG['contract_name']

def write_csv(name, rows):
    with open(DATA / name, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader(); writer.writerows(rows)

def generate_healthcare():
    members=[{'member_id':f'M{i:06d}','age_band':random.choice(['18-34','35-49','50-64','65+']),'plan_type':random.choice(['HMO','PPO','EPO','MEDICARE_ADVANTAGE']),'chronic_condition_count':random.randint(0,5)} for i in range(1,501)]
    providers=[{'provider_id':f'P{i:05d}','provider_type':random.choice(['PCP','SPECIALIST','HOSPITAL','URGENT_CARE','LAB']),'network_status':random.choice(['IN_NETWORK','IN_NETWORK','OUT_OF_NETWORK'])} for i in range(1,121)]
    claims=[]; start=date(2026,1,1)
    for i in range(1,3501):
        m=random.choice(members); p=random.choice(providers); status=random.choice(['PAID','PAID','PAID','DENIED','PENDED'])
        amount=random.uniform(80,6500)*(random.uniform(2,7) if p['provider_type']=='HOSPITAL' else 1)
        claims.append({'claim_id':f'CLM{i:08d}','member_id':m['member_id'],'provider_id':p['provider_id'],'service_date':str(start+timedelta(days=random.randint(0,180))),'diagnosis_group':random.choice(['CARDIO','DIABETES','RESPIRATORY','ORTHO','BEHAVIORAL','PREVENTIVE']),'claim_status':status,'claim_amount':round(amount,2),'denial_reason':random.choice(['AUTH_REQUIRED','ELIGIBILITY','CODING','DUPLICATE','']) if status=='DENIED' else ''})
    write_csv('members.csv',members); write_csv('providers.csv',providers); write_csv('claims.csv',claims)

def build_healthcare():
    claims=pd.read_csv(DATA/'claims.csv'); members=pd.read_csv(DATA/'members.csv'); providers=pd.read_csv(DATA/'providers.csv')
    results=validate_contract(DATA/'claims.csv', BASE/'contracts'/'claims_contract.yml'); write_quality_outputs(results, OUT, 'claims')
    fact=claims.merge(members,on='member_id').merge(providers,on='provider_id')
    fact['denied_flag']=fact['claim_status'].eq('DENIED'); fact['out_network_flag']=fact['network_status'].eq('OUT_OF_NETWORK')
    mart=fact.groupby(['member_id','plan_type','age_band'],as_index=False).agg(claim_count=('claim_id','count'),total_claim_amount=('claim_amount','sum'),denied_claims=('denied_flag','sum'),out_network_claims=('out_network_flag','sum'),chronic_condition_count=('chronic_condition_count','max'),unique_providers=('provider_id','nunique'))
    mart['risk_score']=(mart['total_claim_amount']/10000+mart['denied_claims']*2+mart['out_network_claims']*1.5+mart['chronic_condition_count']*3).round(2)
    mart['risk_band']=mart['risk_score'].apply(lambda x:'HIGH' if x>=25 else 'MEDIUM' if x>=12 else 'LOW')
    mart.to_csv(OUT/'gold_member_claims_risk_mart.csv',index=False)

def generate_financial():
    customers=[{'customer_id':f'CU{i:06d}','segment':random.choice(['RETAIL','SMB','WEALTH']),'kyc_risk':random.choice(['LOW','MEDIUM','HIGH'])} for i in range(1,801)]
    accounts=[{'account_id':f'AC{i:07d}','customer_id':random.choice(customers)['customer_id'],'account_type':random.choice(['CHECKING','SAVINGS','CREDIT'])} for i in range(1,1201)]
    tx=[]; start=date(2026,1,1)
    for i in range(1,6001):
        a=random.choice(accounts); amount=round(random.expovariate(1/220)+random.choice([0,0,0,2500,7500,20000]),2)
        tx.append({'transaction_id':f'TX{i:09d}','customer_id':a['customer_id'],'account_id':a['account_id'],'transaction_date':str(start+timedelta(days=random.randint(0,180))),'transaction_type':random.choice(['CARD','ACH','WIRE','ATM','CHECK']),'transaction_status':random.choice(['POSTED','POSTED','DECLINED','PENDING']),'transaction_amount':amount,'country':random.choice(['US','US','US','CA','GB','AE','IN']),'merchant_category':random.choice(['GROCERY','TRAVEL','FUEL','ELECTRONICS','CASH_EQUIVALENT'])})
    write_csv('customers.csv',customers); write_csv('accounts.csv',accounts); write_csv('transactions.csv',tx)

def build_financial():
    tx=pd.read_csv(DATA/'transactions.csv'); customers=pd.read_csv(DATA/'customers.csv'); accounts=pd.read_csv(DATA/'accounts.csv')
    results=validate_contract(DATA/'transactions.csv', BASE/'contracts'/'transactions_contract.yml'); write_quality_outputs(results, OUT, 'transactions')
    fact=tx.merge(customers,on='customer_id').merge(accounts,on=['account_id','customer_id'])
    fact['high_amount_flag']=fact['transaction_amount']>10000; fact['cross_border_flag']=fact['country'].ne('US'); fact['wire_flag']=fact['transaction_type'].eq('WIRE'); fact['cash_equiv_flag']=fact['merchant_category'].eq('CASH_EQUIVALENT')
    fact['risk_points']=fact['high_amount_flag'].astype(int)*4+fact['cross_border_flag'].astype(int)*3+fact['wire_flag'].astype(int)*3+fact['cash_equiv_flag'].astype(int)*2+(fact['kyc_risk'].eq('HIGH')).astype(int)*4
    fact['review_decision']=fact['risk_points'].apply(lambda x:'MANUAL_REVIEW' if x>=8 else 'MONITOR' if x>=5 else 'AUTO_CLEAR')
    fact.to_csv(OUT/'gold_transaction_risk_events.csv',index=False)
    cust=fact.groupby(['customer_id','segment','kyc_risk'],as_index=False).agg(transaction_count=('transaction_id','count'),total_amount=('transaction_amount','sum'),risk_score=('risk_points','sum'),manual_review_count=('review_decision',lambda s:int((s=='MANUAL_REVIEW').sum())))
    cust['risk_band']=cust['risk_score'].apply(lambda x:'HIGH' if x>=60 else 'MEDIUM' if x>=25 else 'LOW')
    cust.to_csv(OUT/'gold_customer_risk_compliance_mart.csv',index=False)

def generate_retail():
    customers=[{'customer_id':f'C{i:07d}','region':random.choice(['Northeast','South','Midwest','West']),'loyalty_tier':random.choice(['None','Silver','Gold','Platinum'])} for i in range(1,1201)]
    products=[{'product_id':f'SKU{i:06d}','category':random.choice(['Electronics','Grocery','Home','Apparel','Beauty','Automotive']),'seller_type':random.choice(['1P','3P']),'unit_cost':round(random.uniform(3,600),2)} for i in range(1,501)]
    inventory=[{'product_id':p['product_id'],'warehouse':random.choice(['VA-01','NJ-02','TX-03','CA-04']),'on_hand_qty':random.randint(0,800),'reorder_point':random.randint(30,180),'lead_time_days':random.randint(2,21)} for p in products]
    orders=[]; start=date(2026,1,1)
    for i in range(1,8001):
        c=random.choice(customers); p=random.choice(products); qty=random.randint(1,6); price=p['unit_cost']*random.uniform(1.18,3.1)
        orders.append({'order_id':f'O{i:09d}','customer_id':c['customer_id'],'product_id':p['product_id'],'order_date':str(start+timedelta(days=random.randint(0,180))),'order_status':random.choice(['PLACED','SHIPPED','DELIVERED','DELIVERED','RETURNED','CANCELLED']),'quantity':qty,'revenue':round(price*qty,2),'fulfillment_days':random.randint(1,12),'channel':random.choice(['WEB','MOBILE','STORE_PICKUP','MARKETPLACE'])})
    write_csv('customers.csv',customers); write_csv('products.csv',products); write_csv('inventory.csv',inventory); write_csv('orders.csv',orders)

def build_retail():
    orders=pd.read_csv(DATA/'orders.csv'); products=pd.read_csv(DATA/'products.csv'); customers=pd.read_csv(DATA/'customers.csv'); inventory=pd.read_csv(DATA/'inventory.csv')
    results=validate_contract(DATA/'orders.csv', BASE/'contracts'/'orders_contract.yml'); write_quality_outputs(results, OUT, 'orders')
    fact=orders.merge(products,on='product_id').merge(customers,on='customer_id')
    fact['gross_margin']=fact['revenue']-(fact['unit_cost']*fact['quantity']); fact['return_flag']=fact['order_status'].eq('RETURNED'); fact['late_flag']=fact['fulfillment_days']>5
    cat=fact.groupby(['category','seller_type','channel'],as_index=False).agg(orders=('order_id','count'),revenue=('revenue','sum'),gross_margin=('gross_margin','sum'),returns=('return_flag','sum'),late_orders=('late_flag','sum'))
    cat['return_rate']=(cat['returns']/cat['orders']).round(4); cat['late_rate']=(cat['late_orders']/cat['orders']).round(4); cat.to_csv(OUT/'gold_category_channel_performance_mart.csv',index=False)
    sku=fact.groupby('product_id',as_index=False).agg(units_sold=('quantity','sum'),revenue=('revenue','sum'),gross_margin=('gross_margin','sum')).merge(inventory,on='product_id').merge(products[['product_id','category','seller_type']],on='product_id')
    sku['stockout_risk']=sku['on_hand_qty']<sku['reorder_point']; sku['avg_daily_units']=(sku['units_sold']/180).round(2); sku['reorder_qty_recommendation']=(sku['avg_daily_units']*sku['lead_time_days']*1.25).round(0).astype(int)
    sku.to_csv(OUT/'gold_inventory_reorder_mart.csv',index=False)

def generate_iot():
    assets=[{'asset_id':f'AS{i:06d}','asset_type':random.choice(['UTILITY_METER','TRANSFORMER','EV_CHARGER','VEHICLE']),'region':random.choice(['VA','NJ','TX','CA','GA']),'age_years':random.randint(1,20)} for i in range(1,601)]
    telemetry=[]; maintenance=[]; start=datetime(2026,1,1)
    for i in range(1,9001):
        a=random.choice(assets); temp_base=88 if a['asset_type']=='VEHICLE' else 78 if a['asset_type'] in ['UTILITY_METER','EV_CHARGER'] else 96
        telemetry.append({'telemetry_id':f'TEL{i:09d}','asset_id':a['asset_id'],'asset_type':a['asset_type'],'event_ts':str(start+timedelta(minutes=random.randint(0,200000))),'temperature':round(random.gauss(temp_base,24),2),'vibration':round(max(0,random.gauss(18,17)),2),'voltage':round(random.gauss(240,34),2),'error_code':random.choice(['','','','','OVERTEMP','LOW_VOLTAGE','SENSOR_FAULT','VIBRATION_ALERT'])})
    for i in range(1,1201):
        a=random.choice(assets); maintenance.append({'ticket_id':f'MT{i:08d}','asset_id':a['asset_id'],'priority':random.choice(['LOW','MEDIUM','HIGH','CRITICAL']),'status':random.choice(['OPEN','IN_PROGRESS','CLOSED']),'sla_hours':random.choice([24,48,72,168])})
    write_csv('assets.csv',assets); write_csv('telemetry.csv',telemetry); write_csv('maintenance.csv',maintenance)

def build_iot():
    tel=pd.read_csv(DATA/'telemetry.csv'); assets=pd.read_csv(DATA/'assets.csv'); maint=pd.read_csv(DATA/'maintenance.csv')
    results=validate_contract(DATA/'telemetry.csv', BASE/'contracts'/'telemetry_contract.yml'); write_quality_outputs(results, OUT, 'telemetry')
    fact=tel.merge(assets,on=['asset_id','asset_type'])
    fact['overtemp_flag']=fact['temperature']>125; fact['high_vibration_flag']=fact['vibration']>55; fact['voltage_anomaly_flag']=(fact['voltage']<190)|(fact['voltage']>290); fact['error_flag']=fact['error_code'].fillna('').ne('')
    fact['risk_points']=fact['overtemp_flag'].astype(int)*3+fact['high_vibration_flag'].astype(int)*3+fact['voltage_anomaly_flag'].astype(int)*2+fact['error_flag'].astype(int)*2+(fact['age_years']>10).astype(int)
    health=fact.groupby(['asset_id','asset_type','region','age_years'],as_index=False).agg(telemetry_events=('telemetry_id','count'),avg_temperature=('temperature','mean'),avg_vibration=('vibration','mean'),overtemp_events=('overtemp_flag','sum'),vibration_events=('high_vibration_flag','sum'),risk_score=('risk_points','sum'))
    tickets=maint.groupby('asset_id',as_index=False).agg(open_tickets=('status',lambda s:int((s!='CLOSED').sum())),critical_tickets=('priority',lambda s:int((s=='CRITICAL').sum())))
    health=health.merge(tickets,on='asset_id',how='left').fillna({'open_tickets':0,'critical_tickets':0})
    health['risk_band']=health['risk_score'].apply(lambda x:'HIGH' if x>=90 else 'MEDIUM' if x>=35 else 'LOW')
    health.to_csv(OUT/'gold_asset_health_risk_mart.csv',index=False)
    health.sort_values(['risk_score','critical_tickets'],ascending=False).head(100).to_csv(OUT/'gold_field_maintenance_priority_queue.csv',index=False)

def main():
    random.seed(2026)
    globals()[f'generate_{DOMAIN}']()
    globals()[f'build_{DOMAIN}']()
    print(f'Built {DOMAIN} analytics project in {OUT}')

if __name__ == '__main__':
    main()
