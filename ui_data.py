from math import isfinite
from model import Inputs, MODULES, OPTIONAL_FIELDS, active_fields, normalize_modules

LABELS = dict(zip(MODULES, ('Estabilidade longitudinal','Whisker spray','Resistência aerodinâmica','Resistência dos apêndices','Propulsor e interação','Compatibilidade motor','Cavitação')))
PRESETS = {'Análise integrada': MODULES, 'Savitsky (1964)': ('porpoising',), 'Resistência total': ('porpoising','spray','air','lower')}
GROUPS = [
('01 · Geometria do casco',[('loa','LOA (m)'),('lwl','LWL (m)'),('beam','Boca b (m)'),('draft','Calado (m)'),('beta','Deadrise (°)'),('vcg','VCG (m)'),('lcg','LCG (m)'),('thrust_arm','Braço f (m)'),('epsilon','Ângulo eixo (°)')]),
('02 · Operação e fluidos',[('speed','Velocidade (kn)'),('mass','Massa (kg)'),('rho','ρ água (kg/m³)'),('nu','ν água (m²/s)'),('g','g (m/s²)'),('roughness','Rugosidade ΔCf')]),
('03 · Resistência aerodinâmica',[('frontal_area','Área frontal (m²)'),('rho_air','ρ ar (kg/m³)'),('wind','Vento de proa (kn)'),('cd_air','Cd ar')]),
('04 · Apêndices',[('lower_area','Área rabeta (m²)'),('lower_length','Compr. rabeta (m)'),('cd_lower','Cd rabeta'),('motors','Nº motores')]),
('05 · Propulsor e interação',[('propellers','Nº hélices'),('ear','AE/A0'),('diameter','Diâmetro (in)'),('pitch','Passo (in)'),('blades','Nº pás'),('wake','Esteira w'),('deduction','Dedução t'),('eta_r','Ef. rotativa relativa')]),
('06 · Motor e transmissão',[('motor_hp','Potência/motor (hp)'),('motor_torque','Torque motor (N·m)'),('motor_rpm','Rotação máx. (rpm)'),('reduction','Redução i'),('transmission','Ef. transmissão')]),
('07 · Cavitação',[('depth','Imersão eixo (m)'),('pv','Pv (Pa)'),('patm','Patm (Pa)')])]
FIELD_LABELS = dict(item for _,fields in GROUPS for item in fields)
TABS = ('VISÃO GERAL','HIDRODINÂMICA','PROPULSOR','CAVITAÇÃO','MEMORIAL')
PALETTE = ['#176da8','#67a6cd','#9aaebf','#c28b4c','#258772']

def preset(name):
    return {k:k in PRESETS[name] for k in MODULES}

def parse_inputs(raw, modules):
    modules=normalize_modules(modules); values={}
    for k in sorted(active_fields(modules)):
        v=raw.get(k); t='' if v is None else str(v).strip().replace(',','.')
        if not t and k in OPTIONAL_FIELDS: values[k]=None; continue
        try: n=float(t)
        except (ValueError,TypeError): raise ValueError(f'{FIELD_LABELS[k]}: informe um valor numérico.') from None
        if not isfinite(n): raise ValueError(f'{FIELD_LABELS[k]}: valor não finito.')
        values[k]=n
    p=Inputs(**values);p.validate(modules);return p

def fmt(v,n=2):
    if v is None or not isinstance(v,(int,float)) or not isfinite(v):return '—'
    return f'{v:,.{n}f}'.translate(str.maketrans(',.','.,'))

def fmt_scientific(v, n=3):
    if v is None or not isinstance(v, (int, float)) or not isfinite(v):
        return '—'
    mantissa, exponent = f'{v:.{n}e}'.split('e')
    superscript = str(int(exponent)).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))
    return mantissa.replace('.', ',') + ' × 10' + superscript

def series(label,arr,key,color=None,dash=False,scale=1):
    return dict(label=label,points=[dict(x=v['x'],y=None if v.get(key) is None else v[key]*scale) for v in arr],color=color,dash=dash)

def mark(x,y):return None if x is None or y is None else dict(x=x,y=y)

def result_views(d):
    s,r,m=d['savitsky'],d['resistance'],d['modules'];i=d.get('interaction');h=d.get('propeller');p=d.get('porpoising');c=d.get('cavitation')
    def row(key,val,n=2,unit=''):return (key,fmt(val,n)+(' '+unit if unit and val is not None else ''))
    def card(title,subtitle,kind,**kw):return dict(title=title,subtitle=subtitle,kind=kind,**kw)
    def table(title,subtitle,rows):return card(title,subtitle,'table',rows=rows)
    def chart(title,subtitle,lines,xlabel,ylabel,point=None,rows=None):return card(title,subtitle,'chart',lines=lines,xlabel=xlabel,ylabel=ylabel,point=point,rows=rows or [])
    def kpi(title,val,n,unit,sub=''):return (title,fmt(val,n),unit,sub)
    parts=[('Savitsky (1964)',s['R64'])]+[(name,r[k]) for k,name in [('spray','Whisker spray'),('air','Aerodinâmica'),('lower','Motor de popa')] if m[k]]
    active=[LABELS[k] for k in MODULES if m[k]];inactive=[LABELS[k] for k in MODULES if not m[k]]
    scope='Ativos: Savitsky (1964)'+(' · '+' · '.join(active) if active else '')
    if inactive:scope+='\nNão avaliados: '+' · '.join(inactive)+'. As parcelas desativadas não integram a resistência calculada.'
    if s['geometry_valid'] is None:scope+='\nLWL não informado: limite geométrico não verificado.'
    overview=dict(banner=d['verdict']+'\nVelocidade de projeto: '+fmt(d['inputs']['speed'],1)+' kn · Diagnóstico limitado aos módulos ativos.',good=d['verdict'].startswith('Atendimento'),scope=scope,kpis=[kpi('Resistência de Savitsky' if len(parts)==1 else 'RESISTÊNCIA CALCULADA',r['total']/1000,3,'kN','Somente parcelas ativas'),kpi('POTÊNCIA EFETIVA',r['pe'],2,'kW','R × V'),kpi('TRIM DE EQUILÍBRIO',s['tau'],3,'°','Equilíbrio de momentos')],cards=[card('COMPOSIÇÃO DA RESISTÊNCIA','','parts',parts=parts,total=r['total']),card('VERIFICAÇÕES DE PROJETO','','checks',checks=d['checks']),chart('EQUILÍBRIO DE TRIM','Momento residual',[series('ΣM',s['moment_curve'],'y',scale=.001)],'Trim (°)','Momento (kN·m)',mark(s['tau'],0))])
    if h is not None:
        ks=series('Kₜ',h['curves'],'kt');load=series('Carga do casco',h['curves'],'load','#c28b4c',True);op=mark(h.get('J'),h.get('kt'))
        overview['kpis'].append(kpi('EFICIÊNCIA DO HÉLICE',None if h.get('eta') is None else h['eta']*100,2,'%','Águas abertas'))
        overview['cards'].append(chart('PONTO DE OPERAÇÃO','Interseção KT × KTN',[ks,load],'J','Kₜ',op))
    hull=dict(cards=[table('SOLUÇÃO HIDRODINÂMICA','',[row('Cᵥ',s['Cv'],3),row('Cᴸβ',s['CLb'],3),row('Cᴸ0',s['CL0'],3),row('λ',s['lam'],3),row('Lm',s['Lm'],3,'m'),row('Lc',s['Lc'],3,'m'),row('Lk',s['Lk'],3,'m'),row('Calado dinâmico',s['immersion'],3,'m'),row('V₁',s['V1'],3,'m/s'),('Reynolds',fmt_scientific(s['Re'])),row('Cf ITTC-57',s['cf'],7),row('Momento residual',s['M'],6,'N·m'),('Domínio','Dentro dos limites adotados' if s['valid'] is True else 'Limite geométrico não verificado' if s['valid'] is None else 'Fora dos limites adotados')])])
    if p is not None:hull['cards'].append(chart('ESTABILIDADE DINÂMICA','',[series('β = '+k+'°',p['curves'],k) for k in ('0','10','20')],'√(Cᴸβ/2)','Trim crítico (°)',mark(p['x'],s['tau']),[row('Xp',p['x'],5),row('Trim crítico',p['critical'],3,'°'),row('Margem',p['margin'],3,'°'),('Classificação',p['status'])]))
    sw = d.get('sweep', [])
    if sw:
        for idx, (key, title, unit) in enumerate([
            ('R', 'Resistência × velocidade', 'R (kN)'),
            ('P', 'Potência × velocidade', 'P (kW)')
        ]):
            hull['cards'].insert(
                idx,
                chart(title, '',
                    [series('Estimativa', sw, key, '#176da8')],
                    'Velocidade (kn)', unit)
            )
    prop=dict(cards=[]);cav=dict(cards=[])
    if h is not None:
        prop['kpis']=[kpi('Coeficiente de avanço',h.get('J'),4,'J'),kpi('Rotação do hélice',h.get('rpm'),0,'rpm'),kpi('Potência entregue',h.get('power'),2,'kW','Por hélice')]
        if m['motor']:prop['kpis'].append(kpi('Rotação requerida do motor',h.get('engine_rpm'),0,'rpm','Limite: '+fmt(d['inputs']['motor_rpm'],0)+' rpm'))
        prop['cards']=[chart('DIAGRAMA DE ÁGUAS ABERTAS','Série Wageningen B',[ks,series('10Kq',h['curves'],'kq10'),series('η₀',h['curves'],'eta','#258772'),load],'J','Coeficientes',op),table('INTERAÇÃO CASCO–PROPULSOR','',[row('Velocidade de avanço',i['Va'],2,'m/s'),row('Empuxo requerido',i['T'],2,'N'),row('Empuxo produzido',h.get('T'),2,'N'),row('Eficiência do casco',i['eta_h'],4),row('Froude volumétrico',i['Fn'],4),row('Razão Passo/Diâmetro',i['PD'],4),row('KT',h.get('KT'),5),row('KQ',h.get('kq'),5),row('Torque águas abertas',h.get('Q0'),2,'N·m'),row('Torque atrás do casco',h.get('Q'),2,'N·m')]),card('EQUIlíBRIO PROPULSIVO',h['status'],'checks',checks=[v for v in h['checks'] if v['label']=='Equilíbrio numérico'])]
        if m['motor']:prop['cards'].append(card('COMPATIBILIDADE COM O MOTOR','','checks',rows=[row('Rotação requerida',h.get('engine_rpm'),0,'rpm'),row('Rotação máxima informada',d['inputs']['motor_rpm'],0,'rpm'),row('Torque requerido',h.get('engine_q'),2,'N·m'),row('Potência requerida',h.get('engine_power'),2,'kW')],checks=[v for v in h['checks'] if v['label']!='Equilíbrio numérico'] or [dict(label='Motor: sem ponto propulsivo válido',ok=None)]))
    if c is not None:
        cav['cards']=[chart('DIAGRAMA DE BURRILL', '', c['curves'],'σ em 0,7R','τc',mark(c.get('sigma'),c.get('tau'))),table('VERIFICAÇÃO DE CAVITAÇÃO','Critério de 5% no dorso',[row('σ',c.get('sigma'),5),row('τc',c.get('tau'),5),row('Limite τc',c.get('limit'),5),row('AE/A0 atual',d['inputs']['ear'],4),row('AE/A0 mínimo estimado',c.get('ear_min'),4),row('Imersão da ponta',c.get('hmin'),4,'m'),('Resultado',c['status'])])]
    memo=dict(cards=[])
    for key,title in [('savitsky','SAVITSKY'),('porpoising','ESTABILIDADE'),('resistance','RESISTÊNCIAS'),('interaction','INTERAÇÃO CASCO–PROPULSOR'),('propeller','PROPULSOR'),('cavitation','CAVITAÇÃO')]:
        if not isinstance(d.get(key),dict):
            continue
        rows=[]
        for k,v in d[key].items():
            if isinstance(v,list):
                continue
            if isinstance(v,bool): value='Sim' if v else 'Não'
            elif v is None: value='Não verificado'
            elif isinstance(v,(float,int)):
                value=fmt_scientific(v) if k in ('Re','rews','lower_re') or (v != 0 and abs(v)<0.001) else fmt(v,6).rstrip('0').rstrip(',')
            else: value=str(v)
            rows.append((k,value))
        memo['cards'].append(table(title,'',rows))
    return dict(zip(TABS,[overview,hull,prop,cav,memo]))
