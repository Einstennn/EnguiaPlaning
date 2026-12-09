from dataclasses import dataclass, asdict, replace
from math import pi, sqrt, tan, sin, cos, radians, degrees, atan, log10, log, isfinite
from pathlib import Path
import json

COEFF = json.loads(Path(__file__).with_name('coefficients.json').read_text())

@dataclass(frozen=True)
class Inputs:
    loa: float | None = 8
    lwl: float | None = 7.485
    beam: float = 1.35
    draft: float | None = .3
    beta: float = 10
    frontal_area: float = .64
    vcg: float = .4
    lcg: float = 3
    thrust_arm: float = .4
    epsilon: float = 0
    speed: float = 22
    mass: float = 1877
    rho: float = 1000
    rho_air: float = 1.1839
    wind: float = 1
    nu: float = 8.93e-7
    g: float = 9.80665
    pv: float = 3170
    patm: float = 101325
    roughness: float = .0004
    cd_air: float = .7
    lower_area: float = .015
    lower_length: float = .4
    cd_lower: float = .14
    motors: int = 1
    motor_hp: float = 60
    motor_torque: float = 185
    motor_rpm: float = 6600
    reduction: float = 3
    transmission: float = 0.97
    propellers: int = 1
    ear: float = .75
    diameter: float = 13.75
    pitch: float = 15
    blades: int = 4
    depth: float = .42
    wake: float = .03
    deduction: float = 0
    eta_r: float = .97

    def validate(self, modules=None):
        m=normalize_modules(modules)
        for k in active_fields(m):
            v=getattr(self,k)
            if k in OPTIONAL_FIELDS and v is None: continue
            if isinstance(v,bool) or not isinstance(v,(float,int)) or not isfinite(v):
                raise ValueError(f'Entrada numérica necessária: {k}')
        for k in active_fields(m) & POSITIVE_FIELDS:
            v=getattr(self,k)
            if v is not None and v<=0: raise ValueError(f'{k}: deve ser positivo.')
        for k in active_fields(m) & NONNEGATIVE_FIELDS:
            v=getattr(self,k)
            if v is not None and v<0: raise ValueError(f'{k}: deve ser não negativo.')
        for k in active_fields(m) & {'motors','propellers','blades'}:
            v=getattr(self,k)
            if v<1 or int(v)!=v: raise ValueError(f'{k}: informe inteiro positivo.')
        if not 0<=self.beta<=30: raise ValueError('Deadrise deve estar entre 0 e 30°.')
        if self.loa is not None and (self.lcg>self.loa or (self.lwl is not None and self.lwl>self.loa)):
            raise ValueError('LWL e LCG não podem exceder LOA.')
        if m['propeller'] and not (0<=self.wake<1 and 0<=self.deduction<1):
            raise ValueError('w e t devem estar em [0,1).')
        if m['motor'] and not 0<self.transmission<=1: raise ValueError('Eficiência de transmissão deve estar em (0,1].')
        if m['cavitation'] and self.patm+self.rho*self.g*self.depth<=self.pv:
            raise ValueError('Pressão disponível não positiva.')


MODULES=('porpoising','spray','air','lower','propeller','motor','cavitation')
BASE_FIELDS={'loa','lwl','draft','beam','beta','vcg','lcg','thrust_arm','epsilon','speed','mass','rho','nu','g','roughness'}
MODULE_FIELDS={
    'porpoising':set(), 'spray':set(),
    'air':{'frontal_area','rho_air','wind','cd_air'},
    'lower':{'lower_area','lower_length','cd_lower','motors'},
    'propeller':{'propellers','ear','diameter','pitch','blades','wake','deduction','eta_r'},
    'motor':{'motors','motor_hp','motor_torque','motor_rpm','reduction','transmission'},
    'cavitation':{'pv','patm','depth'},
}
OPTIONAL_FIELDS={'loa','lwl','draft'}
POSITIVE_FIELDS={'loa','lwl','beam','mass','speed','rho','rho_air','nu','g','lower_length','diameter','pitch','motor_hp','motor_torque','motor_rpm','reduction','ear','eta_r','transmission','patm'}
NONNEGATIVE_FIELDS={'frontal_area','draft','vcg','lcg','roughness','cd_air','lower_area','cd_lower','depth','pv'}


def normalize_modules(modules=None):
    # Ausência de configuração mantém a análise integrada da v0.1.
    if modules is None: return dict.fromkeys(MODULES,True)
    if not isinstance(modules,dict) or set(modules)!=set(MODULES) or any(type(v) is not bool for v in modules.values()):
        raise ValueError('Informe a configuração booleana de todos os módulos.')
    if not modules['propeller'] and (modules['motor'] or modules['cavitation']):
        raise ValueError('Motor e cavitação dependem da análise do propulsor.')
    return dict(modules)


def active_fields(modules):
    return BASE_FIELDS | set().union(*(MODULE_FIELDS[k] for k,v in modules.items() if v))


def bisect(fun,a,b,tol=1e-11):
    fa,fb=fun(a),fun(b)
    if fa==0:return a
    if fb==0:return b
    if fa*fb>0: raise ValueError('Raiz não delimitada.')
    for _ in range(100):
        m=(a+b)/2; fm=fun(m)
        if fm==0 or b-a<tol:return m
        if fa*fm<0:b=m
        else:a=m;fa=fm
    return (a+b)/2


def find_roots(fun, start, stop, step):
    roots=[]; prev=None
    for i in range(round((stop-start)/step)+1):
        x=start+i*step
        try: y=fun(x)
        except (ValueError,ZeroDivisionError,OverflowError): prev=None;continue
        if not isfinite(y):prev=None;continue
        root=None
        if y==0:root=x
        elif prev and y*prev[1]<0:root=bisect(fun,prev[0],x)
        if root is not None and (not roots or abs(root-roots[-1])>1e-7):roots.append(root)
        prev=(x,y)
    return roots


def cf_ittc(re):
    if re<=100: raise ValueError('Reynolds insuficiente para a linha ITTC-57.')
    return .075/(log10(re)-2)**2


def savitsky(p):
    V=p.speed*.514444; W=p.mass*p.g; b=p.beam; beta=radians(p.beta)
    Cv=V/sqrt(p.g*b); CLb=W/(.5*p.rho*V**2*b*b)
    # CLβ = CL0 - 0.0065 β CL0^0.6 (β em graus)
    CL0=bisect(lambda x:x-.0065*p.beta*x**.6-CLb,0,max(2,CLb*4+1))
    def state(tau):
        tr=radians(tau)
        lam=bisect(lambda l:tau**1.1*(.012*sqrt(l)+.0055*l**2.5/Cv**2)-CL0,0,max(100,CL0*100))
        dyn=.012*sqrt(lam)*tau**1.1
        V1=V*sqrt(1-(dyn-.0065*p.beta*dyn**.6)/(lam*cos(tr)))
        Re=V1*lam*b/p.nu; cf=cf_ittc(Re)
        Rf=.5*p.rho*V1**2*lam*b*b*(cf+p.roughness)/cos(beta)
        Rp=W*tan(tr); R64=Rp+Rf/cos(tr)
        Cp=.75-1/(5.21*Cv**2/lam**2+2.39)
        c=p.lcg-Cp*lam*b; a=p.vcg-b/4*tan(beta)
        M=W*((1-sin(tr)*sin(radians(tau+p.epsilon)))*c/cos(tr)-p.thrust_arm*sin(tr))+Rf*(a-p.thrust_arm)
        Lm=lam*b; Lc=Lm-b*tan(beta)/(2*pi*tan(tr)); Lk=Lm+b*tan(beta)/(2*pi*tan(tr))
        return dict(tau=tau,lam=lam,V1=V1,Re=Re,cf=cf,Rf=Rf,Rp=Rp,R64=R64,Cp=Cp,c=c,a=a,M=M,Lm=Lm,Lc=Lc,Lk=Lk,immersion=Lk*sin(tr))
    roots=find_roots(lambda t:state(t)['M'],2,15,.01)
    if len(roots)!=1: raise ValueError(f'Equilíbrio de trim: {len(roots)} raízes no intervalo 2–15°. Revise entradas.')
    s=state(roots[0]); s.update(Cv=Cv,CLb=CLb,CL0=CL0,load=W/(p.rho*p.g*b**3),V=V,W=W)
    s['empirical_valid']=.5<=s['lam']<=4 and .6<=Cv<=13 and 0<=s['Lc']<=s['Lk']
    s['geometry_valid']=None if p.lwl is None else s['Lk']<=p.lwl
    s['valid']=False if not s['empirical_valid'] or s['geometry_valid'] is False else s['geometry_valid']
    s['moment_curve']=[dict(x=t,y=state(t)['M']) for t in [2+i*.1 for i in range(131)]]
    return s

PORPOISING_COEFF=[(-376.37,329.74,-38.485,1.3415),(-356.05,314.36,-41.674,3.5786),(-254.51,239.65,-23.936,3.0195)]
def porpoising(p,s):
    x=sqrt(s['CLb']/2); b=p.beta
    def poly(c,x):return ((c[0]*x+c[1])*x+c[2])*x+c[3]
    v=[poly(c,x) for c in PORPOISING_COEFF]
    crit=v[0]*(b-10)*(b-20)/200-v[1]*b*(b-20)/100+v[2]*b*(b-10)/200
    valid=.13<=x<=.30 and 0<=b<=20
    margin=crit-s['tau']; status='Indeterminado' if not valid else ('Limite' if abs(margin)<=.001 else ('Estável' if margin>0 else 'Porpoising'))
    curves=[dict(x=.13+i*.005, **{str(j*10):poly(c,.13+i*.005) for j,c in enumerate(PORPOISING_COEFF)}) for i in range(35)]
    return dict(x=x,critical=crit,margin=margin,valid=valid,status=status,curves=curves)


def resistances(p,s,modules=None):
    m=normalize_modules(modules); V=s['V']; out={}
    if m['spray']:
        beta=radians(p.beta); tau=radians(s['tau'])
        alpha=atan(pi*tan(tau)/(2*tan(beta))) if p.beta>0 else 0
        theta=2*alpha/cos(beta)
        lws=p.beam/(4*sin(2*alpha)*cos(beta)) if p.beta>0 else 0
        delta=cos(theta)/(4*sin(2*alpha)*cos(beta)) if p.beta>0 else 0
        rews=V*lws/p.nu; cfws=cf_ittc(rews) if rews else 0
        spray=.5*p.rho*V*V*delta*p.beam**2*cfws
        out.update(spray=spray,alpha=degrees(alpha),theta=degrees(theta),lws=lws,delta=delta,rews=rews,cfws=cfws,spray_valid=p.beta>0 and 0<=theta<=pi/2 and rews>100)
    if m['air']:
        air_rel=V+p.wind*(1852/3600)
        out['air']=.5*p.rho_air*air_rel*abs(air_rel)*p.frontal_area*p.cd_air
    if m['lower']:
        lower_re=V*p.lower_length/p.nu
        out.update(lower=.5*p.rho*V**2*p.lower_area*p.cd_lower*p.motors,lower_re=lower_re,lower_valid=lower_re>=500000)
    total=s['R64']+sum(out[k] for k in ('spray','air','lower') if k in out)
    out.update(total=total,pe=total*V/1000)
    return out


def interaction(p,s,r):
    V=s['V']; Va=V*(1-p.wake); T=r['total']/(p.propellers*(1-p.deduction)); D=p.diameter*.0254
    return dict(Va=Va,T=T,D=D,PD=p.pitch/p.diameter,eta_h=(1-p.deduction)/(1-p.wake),Fn=V/sqrt(p.g*(p.mass/p.rho)**(1/3)),aT=T/(p.rho*Va**2*D**2))


def propeller(p,i,motor=True):
    domain={3:(.35,.8,2.1475),4:(.4,1,2.057),5:(.45,1.05,2.057),6:(.5,.8,2.057),7:(.55,.85,2.057)}
    Z=p.blades; A=p.ear; P=i['PD']; D=i['D']; Va=i['Va']; aT=i['aT']
    if Z not in domain or not domain[Z][0]<=A<=domain[Z][1] or not .6<=P<=1.4:
        return dict(valid=False,status='Fora do domínio geométrico Wageningen B',curves=[],checks=[])
    chord=domain[Z][2]*D*A/Z
    def coeff(J):
        n=Va/(J*D); Re=chord/p.nu*sqrt(Va**2+(.75*pi*n*D)**2); L=log10(Re)-.301
        if Re>2e9:raise ValueError('Reynolds fora do domínio da correção.')
        base=lambda name:sum(c*J**s*P**t*A**u*Z**v for c,s,t,u,v in COEFF[name])
        kt,kq=base('KT'),base('KQ'); dt=dq=0
        if Re>2e6:
            dt=sum(c*v for c,v in zip(COEFF['dKT'],[1,A*J**2,A*P*J,L**2*A*J**2,L*P**6*J**2,L**2*P**6*J**2,L**2*Z*A*J**2,L*Z*A*P*J,L*Z**2*A*P**3*J]))
            dq=sum(c*v for c,v in zip(COEFF['dKQ'],[1,P,Z*P**6,A**2,L*P,L*P**2,L**2*P**2,L*Z*A*J**2,L**2*Z*A*P*J,L*Z*P**6,L**2*Z*P**6,L*A**2,L**2*A**2]))
        return kt+dt,kq+dq,n,Re,dt,dq
    curves=[]
    for j in range(1,151):
        J=j/100
        try:k,q,*_=coeff(J)
        except ValueError:continue
        curves.append(dict(x=J,kt=k,kq10=10*q,eta=J*k/(2*pi*q) if k>0 and q>0 else None,load=aT*J**2))
    roots=find_roots(lambda j:coeff(j)[0]-aT*j*j,.01,1.5,.01)
    if len(roots)!=1:return dict(valid=False,status=f'Equilíbrio propulsivo: {len(roots)} raízes',curves=curves,checks=[])
    J=roots[0]; kt,kq,n,Re,dt,dq=coeff(J); eta=J*kt/(2*pi*kq) if kq>0 else -1
    T=p.rho*n*n*D**4*kt; Q0=p.rho*n*n*D**5*kq; Q=Q0/p.eta_r; power=2*pi*n*Q/1000
    rpm=n*60
    numerical=abs(T-i['T'])/i['T']<=.001 and kt>0 and kq>0 and 0<eta<=1
    checks=[dict(label='Equilíbrio numérico',ok=numerical)]
    out=dict(valid=numerical,status='Convergente' if numerical else 'Rever solução',J=J,kt=kt,kq=kq,eta=eta,n=n,Re=Re,dt=dt,dq=dq,chord=chord,T=T,Q0=Q0,Q=Q,power=power,rpm=rpm,residual=T-i['T'],curves=curves,checks=checks)
    if motor:
        engine_rpm=rpm*p.reduction
        engine_q=Q/(p.reduction*p.transmission); engine_power=power/p.transmission
        checks.extend([dict(label='Rotação máxima do motor',ok=engine_rpm<=p.motor_rpm),dict(label='Torque nominal do motor',ok=engine_q<=p.motor_torque),dict(label='Potência nominal do motor',ok=engine_power<=p.motor_hp*.745699872),dict(label='Um motor por propulsor',ok=p.motors==p.propellers)])
        out.update(engine_rpm=engine_rpm,engine_q=engine_q,engine_power=engine_power)
    return out


def cavitation(p,i,h):
    if not h.get('valid'):return dict(valid=False,status='Indeterminado — sem ponto válido',curves=[])
    D=i['D']; A0=pi*D**2/4; AE=A0*p.ear; AP=AE*(1.067-.229*i['PD']); v=sqrt(i['Va']**2+(.7*pi*h['n']*D)**2)
    q=.5*p.rho*v*v; pressure=p.patm+p.rho*p.g*p.depth-p.pv
    sigma=pressure/q; tau=i['T']/(AP*q); hmin=p.depth-D/2
    lim=.1210244587*log(sigma)+.2829528637
    valid=.2<=sigma<=1.4 and lim>0
    curves=[]
    for label,a,b,lo,hi in [('2,5%',.1050897966,.2416663051,.19,1.65),('5%',.1210244587,.2829528637,.2,1.4),('10%',.1438521255,.3537224344,.15,1.2),('20%',.1764219592,.4547960793,.12,.7)]:
        curves.append(dict(label=label,points=[dict(x=lo+(hi-lo)*j/60,y=a*log(lo+(hi-lo)*j/60)+b) for j in range(61)]))
    return dict(valid=valid,status=('Atende' if tau<=lim else 'Não atende') if valid else 'Indeterminado',sigma=sigma,tau=tau,limit=lim if valid else None,ear_min=i['T']/(q*lim*A0*(1.067-.229*i['PD'])) if valid else None,hmin=hmin,immersed=hmin>0,curves=curves)


def calculate(p, sweep=False, modules=None):
    m=normalize_modules(modules); p.validate(m); s=savitsky(p); r=resistances(p,s,m)
    if r['total']<=0:raise ValueError('Resistência calculada não positiva; modelo fora da aplicação.')
    checks=[dict(label='Domínio empírico de Savitsky',ok=s['empirical_valid']),dict(label='Comprimento molhado ≤ LWL',ok=s['geometry_valid'])]
    out=dict(version='2.0',inputs={k:v for k,v in asdict(p).items() if k in active_fields(m)},modules=m,savitsky=s,resistance=r,checks=checks)
    failures=[]
    if m['porpoising']:
        po=out['porpoising']=porpoising(p,s)
        checks.append(dict(label='Porpoising: estabilidade',ok=True if po['status']=='Estável' else False if po['status']=='Porpoising' else None))
        failures.append(po['status']=='Porpoising')
    if m['spray']:checks.append(dict(label='Domínio de whisker spray',ok=r['spray_valid']))
    if m['lower']:checks.append(dict(label='Reynolds do apêndice',ok=r['lower_valid']))
    if m['propeller']:
        i=out['interaction']=interaction(p,s,r); h=out['propeller']=propeller(p,i,motor=m['motor'])
        checks.extend([dict(label='Froude volumétrico > 2,5',ok=i['Fn']>2.5),dict(label='Domínio e solução do propulsor',ok=h['valid'])]+h['checks'])
        failures.extend(x['ok'] is False for x in h['checks'] if x['label'] not in ('Um motor por propulsor','Equilíbrio numérico'))
        if m['motor'] and not h.get('valid'):checks.append(dict(label='Motor: sem ponto propulsivo válido',ok=None))
        if m['cavitation']:
            c=out['cavitation']=cavitation(p,i,h)
            checks.extend([dict(label='Burrill: limite de 5%',ok=c['status']=='Atende' if c['valid'] else None),dict(label='Imersão geométrica',ok=c.get('immersed'))])
            failures.extend([c['status']=='Não atende',c.get('immersed') is False])
    out['verdict']='Não atende aos critérios ativos' if any(failures) else (('Atendimento preliminar' if all(m.values()) else 'Atendimento aos critérios ativos') if all(x['ok'] is True for x in checks) else 'Indeterminado / revisar domínio')
    if sweep:
        points=[]
        for v in [p.speed*(.75+j*.025) for j in range(21)]:
            try:
                pp=replace(p,speed=v); ss=savitsky(pp); rr=resistances(pp,ss,m)
                valid=ss['valid'] is True and (not m['spray'] or rr['spray_valid']) and (not m['lower'] or rr['lower_valid']) and rr['total']>0
                points.append(dict(x=v,R=rr['total']/1000,P=rr['pe'],trim=ss['tau'],valid=valid))
            except (ValueError,ZeroDivisionError,OverflowError):points.append(dict(x=v,R=None,P=None,trim=None,valid=False))
        out['sweep']=points
    return out

if __name__=='__main__':
    d=calculate(Inputs()); print(json.dumps({k:v for k,v in d.items() if k in ('verdict','checks')},ensure_ascii=False,indent=2))
