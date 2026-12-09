from dataclasses import asdict
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
import json
import tkinter as tk
from tkinter import filedialog, messagebox
try:
    import customtkinter as ctk
except ImportError:
    raise SystemExit('Instale CustomTkinter: python -m pip install -r requirements.txt')
from model import Inputs, calculate, MODULES, OPTIONAL_FIELDS, active_fields
from ui_data import LABELS, PRESETS, GROUPS, TABS, PALETTE, preset, parse_inputs, result_views, fmt
from PIL import Image

BG='#f3f6fa'; WHITE='#ffffff'; INK='#15334d'; TEXT='#253b50'; MUTED='#64788c'; BLUE='#146ba9'; BORDER='#dce5ee'; FIELD='#f9fbfd'; GREEN='#16734e'; RED='#a83236'; AMBER='#986016'
ctk.set_appearance_mode('light');ctk.set_default_color_theme('blue')

class Plot(tk.Canvas):
    """Gráficos vetoriais nativos, redimensionáveis e contínuos."""
    def __init__(self, parent, spec):
        super().__init__(parent, bg=WHITE, highlightthickness=0, height=245, width=290)
        self.spec=spec;self.bind('<Configure>',self.draw)
    def draw(self,event=None):
        self.delete('all');w=max(self.winfo_width(),290);h=max(self.winfo_height(),245)
        d=self.spec;lines=d['lines'];point=d.get('point')
        def good(p):return isinstance(p.get('x'),(float,int)) and isinstance(p.get('y'),(float,int))
        pts=[p for line in lines for p in line['points'] if good(p)]
        if point and good(point):pts.append(point)
        if not pts:
            self.create_text(w/2,h/2,text='Sem resultados disponíveis.',fill=MUTED,font=('Arial',11));return
        x0=min(p['x'] for p in pts);x1=max(p['x'] for p in pts);y0=min(0,min(p['y'] for p in pts));y1=max(p['y'] for p in pts)
        if x1==x0:x1=x0+1
        if y1==y0:y1=y0+1
        left,right,top,bottom=67,w-16,12,h-47
        X=lambda x:left+(x-x0)/(x1-x0)*(right-left)
        Y=lambda y:bottom-(y-y0)/(y1-y0)*(bottom-top)
        for j in range(5):
            y=y0+(y1-y0)*j/4;x=x0+(x1-x0)*j/4
            self.create_line(left,Y(y),right,Y(y),fill='#e2e9f1')
            self.create_text(left-6,Y(y),text=fmt(y,2 if max(abs(y0),abs(y1))<2 else 1),anchor='e',fill=MUTED,font=('Arial',9))
            self.create_text(X(x),bottom+13,text=fmt(x,2),fill=MUTED,font=('Arial',9))
        self.create_line(left,top,left,bottom,right,bottom,fill='#9bacbd')
        for idx,line in enumerate(lines):
            color=line.get('color') or PALETTE[idx%len(PALETTE)];run=[]
            for p in line['points']:
                if good(p):run.extend((X(p['x']),Y(p['y'])))
            if len(run)>=4:self.create_line(*run,fill=color,width=2,dash=(5,4) if line.get('dash') else ())
            elif len(run)==2:self.create_oval(run[0]-2,run[1]-2,run[0]+2,run[1]+2,fill=color,outline='')
        if point and good(point):
            x,y=X(point['x']),Y(point['y']);self.create_oval(x-5,y-5,x+5,y+5,fill='#bf4b42',outline=WHITE,width=2)
        self.create_text((left+right)/2,h-8,text=d['xlabel'],fill=MUTED,font=('Arial',10))
        self.create_text(12,(top+bottom)/2,text=d['ylabel'],angle=90,fill=MUTED,font=('Arial',10))

class EnguiaPlaning(ctk.CTk):
    def __init__(self, auto_run=True):
        super().__init__();self.title('ENGUIA PLANING · Engenharia Naval');self.configure(fg_color=BG)
        self.geometry('1440x900');self.minsize(1000,650)
        self.last=None;self.generation=0;self.busy=False;self.suspend=False;self.queue=Queue();self.current_tab=TABS[0]
        self.values={k:tk.StringVar(value='' if v is None else str(v)) for k,v in asdict(Inputs()).items()}
        self.module_vars={k:tk.BooleanVar(value=True) for k in MODULES};self.mode=tk.StringVar(value='Análise integrada');self.sweep=tk.BooleanVar(value=True)
        self.field_widgets={};self.groups=[];self.checkboxes={};self.nav_buttons={};self.views={};self.result_data=None;self.rendered=set();self.layout_columns=0;self.resize_job=None
        self.grid_columnconfigure(1,weight=1);self.grid_rowconfigure(1,weight=1)
        self.build_header();self.build_sidebar();self.build_main()
        for v in self.values.values():v.trace_add('write',self.changed)
        self.sync_modules();self.after(60,self.poll);self.bind('<Configure>',self.on_resize,add='+')
        if auto_run:self.after(200,self.run)
    def label(self,parent,text,**kw):
        return ctk.CTkLabel(parent,text=text,text_color=kw.pop('text_color',TEXT),anchor=kw.pop('anchor','w'),**kw)
    def build_header(self):

        # Criação do cabeçalho
        head = ctk.CTkFrame(
            self,
            fg_color=WHITE,
            corner_radius=0,
            border_width=1,
            border_color=BORDER,
            height=90
        )

        head.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew"
        )

        head.grid_columnconfigure(1, weight=1)

        # Caminho da logo
        logo_path = (
            Path(__file__).resolve().parent
            / "assets"
            / "logo.png"
        )

        # Carregamento da imagem
        self.logo_image = ctk.CTkImage(
            light_image=Image.open(logo_path),
            size=(236, 60)
        )

        # Inserção da logo
        self.logo_label = ctk.CTkLabel(
            head,
            image=self.logo_image,
            text=""
        )

        self.logo_label.grid(
            row=0,
            column=0,
            rowspan=2,
            padx=(22, 12),
            pady=14
        )

        # Nome do software
        self.label(
            head,
            "ENGUIA PLANING",
            font=("Segoe UI", 25, "bold"),
            text_color=INK
        ).grid(
            row=0,
            column=1,
            sticky="sw",
            pady=(9, 0)
        )

        # Subtítulo
        self.label(
            head,
            "HIDRODINÂMICA & PROPULSÃO",
            font=("Segoe UI", 14),
            text_color=MUTED
        ).grid(
            row=1,
            column=1,
            sticky="nw",
            pady=(0, 9)
        )

        # Identificação da versão
        self.label(
            head,
            "TCC · ENGENHARIA NAVAL",
            font=("Segoe UI", 12),
            text_color=MUTED
        ).grid(
            row=0,
            column=2,
            rowspan=2,
            padx=25
        )
    
    def build_sidebar(self):
        side=ctk.CTkFrame(self,width=325,fg_color=WHITE,corner_radius=0);side.grid(row=1,column=0,sticky='ns');side.grid_columnconfigure(0,weight=1);side.grid_rowconfigure(1,weight=1);side.grid_propagate(False)
        title=ctk.CTkFrame(side,fg_color='transparent');title.grid(row=0,column=0,sticky='ew',padx=14,pady=(10,4));self.label(title,'PARÂMETROS DE PROJETO',font=('Segoe UI',16,'bold'),text_color=INK).pack(anchor='w');self.label(title,'Caso inicial · edite os valores.',font=('Segoe UI',12),text_color=MUTED).pack(anchor='w')
        scroll=ctk.CTkScrollableFrame(side,fg_color=WHITE,corner_radius=0);scroll.grid(row=1,column=0,sticky='nsew',padx=(9,3),pady=2);scroll.grid_columnconfigure(0,weight=1)
        box=ctk.CTkFrame(scroll,fg_color=FIELD,border_width=1,border_color=BORDER,corner_radius=9);box.grid(row=0,column=0,sticky='ew',padx=3,pady=5);box.grid_columnconfigure(0,weight=1)
        self.label(box,'TIPO DE ANÁLISE',font=('Segoe UI',14,'bold')).grid(row=0,column=0,sticky='w',padx=10,pady=(8,3))
        ctk.CTkOptionMenu(box,values=[*PRESETS,'Personalizada'],variable=self.mode,command=self.select_preset,fg_color=BLUE,button_color='#105887',width=240).grid(row=1,column=0,sticky='ew',padx=10,pady=3)
        ctk.CTkCheckBox(box,text='Savitsky (1964) · obrigatório',state='disabled', checkbox_height=16, checkbox_width=16, width=23,variable=tk.BooleanVar(value=True),font=('Segoe UI',12)).grid(row=2,column=0,sticky='w',padx=10,pady=4)
        for idx,k in enumerate(MODULES,3):
            check=ctk.CTkCheckBox(box,text=LABELS[k],variable=self.module_vars[k],command=self.toggle_module,font=('Segoe UI',12),text_color=TEXT,fg_color=BLUE,checkbox_width=16,checkbox_height=16,height=23);check.grid(row=idx,column=0,sticky='w',padx=10,pady=1);self.checkboxes[k]=check
        self.label(box,'Motor e cavitação dependem do propulsor.',font=('Segoe UI',12),text_color=MUTED,wraplength=245).grid(row=10,column=0,sticky='w',padx=10,pady=(3,8))
        for idx,(name,fields) in enumerate(GROUPS,1):
            group=ctk.CTkFrame(scroll,fg_color=WHITE,border_width=1,border_color=BORDER,corner_radius=8);group.grid(row=idx,column=0,sticky='ew',padx=3,pady=4);group.grid_columnconfigure(0,weight=1)
            body=ctk.CTkFrame(group,fg_color='transparent');body.grid_columnconfigure((0,1),weight=1,uniform='fields');body.grid(row=1,column=0,sticky='ew',padx=6,pady=(0,6))
            info={'frame':group,'body':body,'open':idx<=2,'name':name,'keys':[k for k,_ in fields]}
            button=ctk.CTkButton(group,text=('▾ ' if info['open'] else '▸ ')+name,anchor='w',fg_color='transparent',text_color=INK,hover_color='#edf3f9',font=('Segoe UI',12,'bold'),command=lambda a=info:self.toggle_group(a));button.grid(row=0,column=0,sticky='ew',padx=3,pady=3);info['button']=button
            for j,(key,label) in enumerate(fields):
                cell=ctk.CTkFrame(body,fg_color='transparent');cell.grid(row=j//2,column=j%2,sticky='ew',padx=3,pady=3);cell.grid_columnconfigure(0,weight=1)
                self.label(cell,label+(' *' if key in OPTIONAL_FIELDS else ''),font=('Segoe UI',12),text_color=MUTED).grid(row=0,column=0,sticky='w')
                ctk.CTkEntry(cell,textvariable=self.values[key],width=110,height=29,fg_color=FIELD,border_color=BORDER,text_color=INK,font=('Segoe UI',12)).grid(row=1,column=0,sticky='ew');self.field_widgets[key]=cell
            if not info['open']:body.grid_remove()
            self.groups.append(info)
        self.label(scroll,'* Campos opcionais. Use ponto ou vírgula decimal.',text_color=MUTED,font=('Segoe UI',12),wraplength=265).grid(row=len(GROUPS)+1,column=0,sticky='w',padx=6,pady=4)
        foot=ctk.CTkFrame(side,fg_color=WHITE,corner_radius=0);foot.grid(row=2,column=0,sticky='ew',padx=12,pady=10);foot.grid_columnconfigure(0,weight=1)
        self.run_button=ctk.CTkButton(foot,text='Calcular análise',command=self.run,fg_color=BLUE,font=('Segoe UI',12,'bold'),height=35);self.run_button.grid(row=0,column=0,sticky='ew',padx=(0,6))
        ctk.CTkButton(foot,text='Restaurar', font=('Segoe UI',12,'bold'),width=85,height=35,command=self.reset,fg_color=WHITE,border_width=1,border_color=BORDER,text_color=BLUE,hover_color=BG).grid(row=0,column=1)
        ctk.CTkCheckBox(foot,text='Varredura de velocidades',variable=self.sweep,command=self.changed,text_color=TEXT,fg_color=BLUE,font=('Segoe UI',12)).grid(row=1,column=0,columnspan=2,sticky='w',pady=(9,0))
    def build_main(self):
        main=ctk.CTkFrame(self,fg_color=BG,corner_radius=0);main.grid(row=1,column=1,sticky='nsew',padx=16,pady=(10,6));main.grid_columnconfigure(0,weight=1);main.grid_rowconfigure(4,weight=1)
        heading=ctk.CTkFrame(main,fg_color='transparent');heading.grid(row=0,column=0,sticky='ew');heading.grid_columnconfigure(0,weight=1)
        self.label(heading,'ESTUDO DE DESEMPENHO',font=('Segoe UI',12,'bold'),text_color=BLUE).grid(row=0,column=0,sticky='w');self.label(heading,'ANÁLISE MODULAR CASCO–HÉLICE',font=('Segoe UI',24,'bold'),text_color=INK).grid(row=1,column=0,sticky='w');self.label(heading,'Savitsky (1964 / 2007) · Wageningen B · Burrill',font=('Segoe UI',14),text_color=MUTED).grid(row=2,column=0,sticky='w',pady=(0,6))
        self.export_button=ctk.CTkButton(heading,text='↓ Exportar JSON',command=self.export,state='disabled',fg_color=WHITE,hover_color='#e9f0f7',border_width=1,border_color=BORDER,text_color=BLUE);self.export_button.grid(row=0,column=1,rowspan=3,sticky='e',padx=(8,0))
        self.status=self.label(main,'',text_color=MUTED,font=('Segoe UI',12),wraplength=620);self.status.grid(row=1,column=0,sticky='ew',pady=(2,5))
        nav=ctk.CTkFrame(main,fg_color='transparent');nav.grid(row=2,column=0,sticky='ew',pady=(2,5))
        for j,name in enumerate(TABS):
            nav.grid_columnconfigure(j,weight=1);b=ctk.CTkButton(nav,text=name,width=92,height=34,corner_radius=6,command=lambda n=name:self.show_tab(n),fg_color=WHITE,text_color=MUTED,hover_color='#e6edf5',font=('Segoe UI',14,'bold'));b.grid(row=0,column=j,sticky='ew',padx=2);self.nav_buttons[name]=b
        self.content=ctk.CTkFrame(main,fg_color='transparent');self.content.grid(row=4,column=0,sticky='nsew');self.content.grid_columnconfigure(0,weight=1);self.content.grid_rowconfigure(0,weight=1)
        for name in TABS:
            view=ctk.CTkScrollableFrame(self.content,fg_color=BG,corner_radius=0);view.grid(row=0,column=0,sticky='nsew');view.grid_remove();view.grid_columnconfigure(0,weight=1);self.views[name]=view
        self.label(main,'Projeto preliminar · Verificação computacional, não validação experimental · Extrapolação não equivale a aprovação.',font=('Segoe UI',12),text_color=MUTED,wraplength=700).grid(row=5,column=0,sticky='w',pady=(4,0));self.show_tab(TABS[0])
    def on_resize(self,event):
        if event.widget is not self:return
        mode=(self.winfo_width()<1130,self.winfo_width()<1250)
        if mode==self.layout_columns:return
        self.layout_columns=mode
        if self.resize_job is not None:self.after_cancel(self.resize_job)
        self.resize_job=self.after(160,self.refresh_layout)
    def refresh_layout(self):
        self.resize_job=None
        if self.result_data is not None:
            self.rendered.clear();self.render_tab(self.current_tab)
    def toggle_group(self,a):
        a['open']=not a['open'];a['button'].configure(text=('▾ ' if a['open'] else '▸ ')+a['name']);a['body'].grid() if a['open'] else a['body'].grid_remove()
    def modules(self):return {k:bool(v.get()) for k,v in self.module_vars.items()}
    def select_preset(self,name):
        if name in PRESETS:
            for k,v in preset(name).items():self.module_vars[k].set(v)
            self.sync_modules()
    def toggle_module(self):self.mode.set('Personalizada');self.sync_modules()
    def sync_modules(self):
        has_prop=self.module_vars['propeller'].get()
        for k in ('motor','cavitation'):
            if not has_prop:self.module_vars[k].set(False)
            self.checkboxes[k].configure(state='normal' if has_prop else 'disabled')
        m=self.modules();fields=active_fields(m)
        for k,w in self.field_widgets.items():w.grid() if k in fields else w.grid_remove()
        for a in self.groups:a['frame'].grid() if any(k in fields for k in a['keys']) else a['frame'].grid_remove()
        for name,key in [('PROPULSOR','propeller'),('CAVITAÇÃO','cavitation')]:
            self.nav_buttons[name].grid() if m[key] else self.nav_buttons[name].grid_remove()
            if self.current_tab==name and not m[key]:self.show_tab(TABS[0])
        self.changed()
    def changed(self,*args):
        if self.suspend:return
        self.generation+=1;self.last=None;self.result_data=None;self.rendered.clear();self.export_button.configure(state='disabled');self.status.configure(text='Configuração alterada. Clique em Calcular análise.',text_color=AMBER)
        for view in self.views.values():
            for child in view.winfo_children():child.destroy()
            self.label(view,'Aguardando cálculo.',text_color=MUTED).pack(anchor='w',padx=12,pady=14)
    def reset(self):
        self.suspend=True
        for k,v in asdict(Inputs()).items():self.values[k].set('' if v is None else str(v))
        self.sweep.set(True);self.mode.set('Análise integrada');self.suspend=False;self.select_preset('Análise integrada')
        if not self.busy:self.run()
    def run(self):
        if self.busy:return
        m=self.modules();self.changed()
        try:p=parse_inputs({k:v.get() for k,v in self.values.items()},m)
        except ValueError as e:self.status.configure(text='Falha de cálculo: '+str(e),text_color=RED);return
        generation=self.generation;sweep=bool(self.sweep.get());self.busy=True;self.run_button.configure(state='disabled',text='Calculando…');self.status.configure(text='Processando os módulos selecionados…',text_color=BLUE)
        def worker():
            try:self.queue.put((generation,calculate(p,sweep=sweep,modules=m),None))
            except Exception as e:self.queue.put((generation,None,str(e)))
        Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            generation,data,error=self.queue.get_nowait();self.busy=False;self.run_button.configure(state='normal',text='Calcular análise')
            if generation==self.generation:
                if error:self.status.configure(text='Falha de cálculo: '+error,text_color=RED)
                else:self.apply_result(data)
        except Empty:pass
        self.after(60,self.poll)
    def apply_result(self,data):
        self.last=data;self.result_data=result_views(data);self.rendered.clear();self.export_button.configure(state='normal');self.status.configure(text='Cálculo concluído · '+data['verdict'],text_color=GREEN if data['verdict'].startswith('Atendimento') else AMBER)
        self.render_tab(self.current_tab)
    def show_tab(self,name):
        self.current_tab=name
        for n,v in self.views.items():
            if n==name:v.grid()
            else:v.grid_remove()
            self.nav_buttons[n].configure(fg_color=BLUE if n==name else WHITE,text_color=WHITE if n==name else MUTED,hover_color='#105887' if n==name else '#e6edf5')
        if self.result_data is not None:self.render_tab(name)
    def card(self,parent,title,subtitle=''):
        c=ctk.CTkFrame(parent,fg_color=WHITE,border_color=BORDER,border_width=1,corner_radius=10)
        self.label(c,title,font=('Segoe UI',15,'bold'),text_color=INK,wraplength=310).pack(anchor='w',fill='x',padx=13,pady=(11,0));
        if subtitle:self.label(c,subtitle,font=('Segoe UI',11),text_color=MUTED,wraplength=310,justify='left').pack(anchor='w',fill='x',padx=13,pady=(1,5))
        return c
    def table(self,parent,rows):
        frame=ctk.CTkFrame(parent,fg_color='transparent');frame.pack(fill='x',padx=12,pady=(4,10));frame.grid_columnconfigure(0,weight=1)
        for j,(key,value) in enumerate([('Parâmetro','Valor'),*rows]):
            f=('Segoe UI',12,'bold') if j==0 else ('Segoe UI',12)
            self.label(frame,str(key),font=f,wraplength=160,justify='left').grid(row=j*2,column=0,sticky='w',pady=4)
            self.label(frame,str(value),font=f,anchor='e',wraplength=160,justify='right').grid(row=j*2,column=1,sticky='e',pady=4,padx=(5,0))
            ctk.CTkFrame(frame,fg_color='#edf1f5',height=1,corner_radius=0).grid(row=j*2+1,column=0,columnspan=2,sticky='ew')
    def check_rows(self,parent,checks):
        frame=ctk.CTkFrame(parent,fg_color='transparent');frame.pack(fill='x',padx=12,pady=(4,10));frame.grid_columnconfigure(0,weight=1)
        for j,c in enumerate(checks):
            ok=c['ok'];color=GREEN if ok is True else RED if ok is False else AMBER;label='Atende' if ok is True else 'Rever' if ok is False else 'Indeterminado'
            self.label(frame,c['label'],font=('Segoe UI',12),wraplength=215,justify='left').grid(row=j,column=0,sticky='w',pady=3)
            self.label(frame,label,font=('Segoe UI',12,'bold'),text_color=color,fg_color='#e8f5ec' if ok is True else '#fff0ed' if ok is False else '#fff2df',corner_radius=4,anchor='center').grid(row=j,column=1,sticky='e',padx=(5,0),pady=3)
    def render_card(self,parent,spec):
        c=self.card(parent,spec['title'],spec['subtitle']);kind=spec['kind']
        if kind=='chart':
            Plot(c,spec).pack(fill='x',padx=7,pady=5)
            legend=ctk.CTkFrame(c,fg_color='transparent');legend.pack(fill='x',padx=12,pady=(0,7))
            labels=[(s['label'],s.get('color') or PALETTE[j%len(PALETTE)]) for j,s in enumerate(spec['lines'])]
            if spec.get('point'):labels.append(('Operação','#bf4b42'))
            for j,(name,color) in enumerate(labels):self.label(legend,'● '+name,text_color=color,font=('Segoe UI',12),wraplength=145).grid(row=j//2,column=j%2,sticky='w',padx=(0,8))
        if kind=='parts':
            for j,(name,v) in enumerate(spec['parts']):
                p=v/spec['total'];r=ctk.CTkFrame(c,fg_color='transparent');r.pack(fill='x',padx=13,pady=(5,2));self.label(r,name,font=('Segoe UI',12)).pack(side='left');self.label(r,fmt(v)+' N · '+fmt(p*100,1)+'%',font=('Segoe UI',12,'bold')).pack(side='right');bar=ctk.CTkProgressBar(c,progress_color=PALETTE[j],fg_color='#edf1f5',height=8);bar.pack(fill='x',padx=13,pady=(0,5));bar.set(max(0,min(1,p)))
            self.label(c,'Soma: '+fmt(spec['total'])+' N',text_color=MUTED,font=('Segoe UI',12)).pack(anchor='w',padx=13,pady=8)
        if spec.get('rows'):self.table(c,spec['rows'])
        if kind=='checks':self.check_rows(c,spec['checks'])
        return c
    def render_tab(self,name):
        if name in self.rendered:return
        v=self.views[name]
        for child in v.winfo_children():child.destroy()
        d=self.result_data[name];row=0
        if d.get('banner'):
            good=d['good'];self.label(v,d['banner'],font=('Segoe UI',14,'bold'),text_color=GREEN if good else AMBER,fg_color='#e9f6ed' if good else '#fff4e5',corner_radius=8,wraplength=max(340,min(720,self.winfo_width()-410)),justify='left').pack(fill='x',padx=3,pady=(3,9),ipadx=10,ipady=8)
            c=self.card(v,'Escopo do cálculo');c.pack(fill='x',padx=3,pady=4);self.label(c,d['scope'],font=('Segoe UI',12),text_color=MUTED,wraplength=max(320,min(680,self.winfo_width()-430)),justify='left').pack(anchor='w',padx=13,pady=9)
        if d.get('kpis'):
            band=ctk.CTkFrame(v,fg_color='transparent');band.pack(fill='x',pady=(5,7));cols=2 if self.winfo_width()<1250 else len(d['kpis'])
            for j in range(cols):band.grid_columnconfigure(j,weight=1,uniform='kpi')
            for j,(title,value,unit,sub) in enumerate(d['kpis']):
                c=ctk.CTkFrame(band,fg_color=WHITE,border_width=1,border_color=BORDER,corner_radius=9);c.grid(row=j//cols,column=j%cols,sticky='nsew',padx=3,pady=3);self.label(c,title,font=('Segoe UI',12),text_color=MUTED,wraplength=160,justify='left').pack(anchor='w',padx=10,pady=(10,0));self.label(c,value+' '+unit,font=('Segoe UI',21,'bold'),text_color=INK).pack(anchor='w',padx=10);self.label(c,sub,font=('Segoe UI',10),text_color=MUTED,wraplength=155).pack(anchor='w',padx=10,pady=(0,10))
        grid=ctk.CTkFrame(v,fg_color='transparent');grid.pack(fill='x');cols=1 if self.winfo_width()<1130 else 2
        for j in range(cols):grid.grid_columnconfigure(j,weight=1,uniform='result')
        for j,s in enumerate(d['cards']):self.render_card(grid,s).grid(row=j//cols,column=j%cols,sticky='nsew',padx=4,pady=5)
        if not d['cards']:self.label(v,'Módulo não avaliado.',text_color=MUTED).pack(anchor='w',padx=10,pady=12)
        self.rendered.add(name)
    def export(self):
        if self.last is None:return
        path=filedialog.asksaveasfilename(parent=self,title='Exportar memorial de cálculo',defaultextension='.json',initialfile='EnguiaPlaning_resultados.json',filetypes=[('JSON','*.json')])
        if not path:return
        try:Path(path).write_text(json.dumps(dict(self.last,interface_version='2.1-desktop',software_version='1.0.0'),ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
        except (OSError,ValueError) as e:messagebox.showerror('Exportação',str(e),parent=self);return
        self.status.configure(text='Memorial exportado: '+Path(path).name,text_color=GREEN)

if __name__=='__main__':
    EnguiaPlaning().mainloop()
