from pathlib import Path
import pandas as pd
import yaml

def validate_contract(csv_path, contract_path):
    df = pd.read_csv(csv_path)
    contract = yaml.safe_load(Path(contract_path).read_text(encoding='utf-8'))
    results = []
    for column, rules in contract.get('columns', {}).items():
        if column not in df.columns:
            results.append({'column': column, 'check': 'exists', 'status': 'FAIL', 'failures': len(df)})
            continue
        if rules.get('nullable') is False:
            failures = int(df[column].isna().sum())
            results.append({'column': column, 'check': 'not_null', 'status': 'PASS' if failures == 0 else 'FAIL', 'failures': failures})
        if rules.get('unique') is True:
            failures = int(df[column].duplicated().sum())
            results.append({'column': column, 'check': 'unique', 'status': 'PASS' if failures == 0 else 'FAIL', 'failures': failures})
        if 'accepted_values' in rules:
            allowed = set(rules['accepted_values'])
            failures = int((~df[column].isin(allowed)).sum())
            results.append({'column': column, 'check': 'accepted_values', 'status': 'PASS' if failures == 0 else 'FAIL', 'failures': failures})
        if 'min' in rules:
            failures = int((pd.to_numeric(df[column], errors='coerce') < rules['min']).sum())
            results.append({'column': column, 'check': 'min_value', 'status': 'PASS' if failures == 0 else 'FAIL', 'failures': failures})
        if 'max' in rules:
            failures = int((pd.to_numeric(df[column], errors='coerce') > rules['max']).sum())
            results.append({'column': column, 'check': 'max_value', 'status': 'PASS' if failures == 0 else 'FAIL', 'failures': failures})
    return pd.DataFrame(results)

def quality_score(results):
    return round(((results['status'] == 'PASS').sum() / len(results)) * 100, 2) if len(results) else 0.0

def write_quality_outputs(results, output_dir, dataset):
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(output_dir / f'{dataset}_quality_results.csv', index=False)
    pd.DataFrame([{'dataset': dataset, 'quality_score': quality_score(results), 'total_checks': len(results), 'failed_checks': int((results['status'] == 'FAIL').sum()), 'publish_decision': 'APPROVED' if quality_score(results) >= 95 else 'REVIEW_REQUIRED'}]).to_csv(output_dir / f'{dataset}_quality_scorecard.csv', index=False)
