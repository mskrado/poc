"""Apply recon-rules.md to one run's extracted values. Flags only; never decides what is owed."""
import json,sys
r=json.load(open(sys.argv[1])); v={f['name'].replace('max_you_may_billed','max_you_may_be_billed'):f for f in r['fields']}
val=lambda n:(v.get(n) or {}).get('normalized',{}).get('value')
st=lambda n:(v.get(n) or {}).get('status')
out=[]
def flag(rule,ok,detail): out.append({"rule":rule,"to_person":not ok,"detail":detail})
flag("dates", val('bill.date_of_service')==val('msn.date_of_service'), f"bill {val('bill.date_of_service')} vs notice {val('msn.date_of_service')}")
for code in ("92014","17000","99213"):
    b=val(f'bill.line_{code}.patient_balance'); m=val(f'msn.line_{code}.max_you_may_be_billed')
    if st(f'msn.line_{code}.max_you_may_be_billed')=='not_in_document': flag(f"line {code}",False,f"bill {b}, no notice line")
    else: flag(f"line {code}", b is not None and m is not None and b<=m, f"bill {b} vs notice max {m}")
flag("totals", val('bill.amount_due')<=val('msn.total_max_you_may_be_billed'), f"due {val('bill.amount_due')} vs notice max {val('msn.total_max_you_may_be_billed')}")
flag("payer", val('bill.insurance_on_file')!='self-pay', f"bill payer {val('bill.insurance_on_file')} with an insurer notice present")
print(json.dumps(out,indent=1))
