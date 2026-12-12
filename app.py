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
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import MaxNLocator, FuncFormatter
from math import isfinite

# ==================================================
# IDENTIDADE VISUAL — ENGUIAPLANING
# ==================================================

# Cores institucionais              
PRIMARY       = '#006B70'             
SECONDARY     = '#009B9D'
ACCENT        = '#00B5CC'
PRIMARY_HOVER = '#004B53'

# Superfícies e componentes
BACKGROUND    = '#F2F6F6'
SURFACE       = '#FFFFFF'
SECTION_BG    = '#DDEEEF'
INPUT_BG      = '#F7FAFA'
BORDER        = '#D5E3E3'
TEXT_WHITE    = '#FFFFFF'

# Tipografia
TEXT_PRIMARY   = '#000000'
TEXT_SECONDARY = '#607577'

# Indicadores de condição
SUCCESS = "#008952"
DANGER  = "#FF0008"
WARNING = "#FF9100"

# Configuração da interface
ctk.set_appearance_mode('light')
ctk.set_default_color_theme('blue')

class Plot(ctk.CTkFrame):

    def __init__(self, parent, spec):
        super().__init__(parent,fg_color=SURFACE,corner_radius=0)
        self.spec = spec
        # Configuração da figura
        self.fig = Figure(figsize=(5.5, 3.5),dpi=120,facecolor=SURFACE,layout='constrained')
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig,master=self)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        self.draw()

    def draw(self):
        self.ax.clear()
        ax = self.ax
        d = self.spec

        # Configuração visual
        ax.set_facecolor(SURFACE)
        ax.set_axisbelow(True)

        ax.grid(True,color=BORDER,linestyle='--',linewidth=0.6,alpha=0.8)

        # Contornos dos eixos
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        for side in ['left', 'bottom']:
            ax.spines[side].set_color(TEXT_SECONDARY)
            ax.spines[side].set_linewidth(0.8)

        # Paleta dos gráficos
        colors = [PRIMARY,SECONDARY,'#65A844',WARNING,'#607577',DANGER]

        # Plotagem das curvas
        for idx, line in enumerate(d['lines']):

            x = []
            y = []

            for p in line['points']:

                px = p.get('x')
                py = p.get('y')

                valid = (
                    isinstance(px, (int, float))
                    and isinstance(py, (int, float))
                    and isfinite(px)
                    and isfinite(py))

                if valid:
                    x.append(px)
                    y.append(py)
                else:
                    x.append(float('nan'))
                    y.append(float('nan'))

            ax.plot(
                x,
                y,
                label=line['label'],
                color=line.get('color')
                      or colors[idx % len(colors)],
                linewidth=2.0,
                linestyle='--' if line.get('dash') else '-',
                antialiased=True,
                marker='o' if len(x) == 1 else None
            )

        # Ponto de operação
        point = d.get('point')

        if point:

            px = point.get('x')
            py = point.get('y')

            if (
                isinstance(px, (int, float))
                and isinstance(py, (int, float))
                and isfinite(px)
                and isfinite(py)
            ):

                ax.scatter(px,py,color=DANGER,edgecolors=SURFACE,linewidths=1.2,s=55,zorder=10,label='Operação')

        # Identificação dos eixos
        ax.set_xlabel(d['xlabel'],fontsize=10,color=TEXT_PRIMARY,labelpad=8)

        ax.set_ylabel(d['ylabel'],fontsize=10,color=TEXT_PRIMARY,labelpad=8)

        # Configuração das escalas
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6))

        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))

        ax.tick_params(axis='both',labelsize=9,colors=TEXT_PRIMARY,length=3,width=0.8)

        # Separador decimal brasileiro
        formatter = FuncFormatter(lambda value, pos:f'{value:.4g}'.replace('.', ','))

        ax.xaxis.set_major_formatter(formatter)
        ax.yaxis.set_major_formatter(formatter)

        # Margens internas
        ax.margins(x=0.04, y=0.08)

        # Legenda horizontal
        handles, labels = ax.get_legend_handles_labels()

        if handles:
            ax.legend(loc='upper center',bbox_to_anchor=(0.5, -0.20),ncol=min(len(labels), 5),fontsize=8,frameon=False,handlelength=2.2,columnspacing=1.2)

class EnguiaPlaning(ctk.CTk):
    def __init__(self, auto_run=True):
        super().__init__();self.title('ENGUIA PLANING · Engenharia Naval');self.configure(fg_color=BACKGROUND)
        self.iconbitmap(str(Path(__file__).resolve().parent / "assets" / "logo_light.ico"))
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
        return ctk.CTkLabel(parent,text=text,text_color=kw.pop('text_color',TEXT_PRIMARY),anchor=kw.pop('anchor','w'),**kw)
    
    def build_header(self):
        # Criação do cabeçalho
        head = ctk.CTkFrame(self, fg_color=PRIMARY, corner_radius=0, border_width=1, border_color=BORDER, height=90)
        head.grid(row=0,column=0,columnspan=2,sticky="ew")
        head.grid_columnconfigure(0, weight=1)
        # Caminho da logo
        logo_path = (Path(__file__).resolve().parent/ "assets"/ "logo.png")
        # Carregamento da imagem
        self.logo_image = ctk.CTkImage(light_image=Image.open(logo_path),size=(236, 60))
        # Inserção da logo
        self.logo_label = ctk.CTkLabel(head,image=self.logo_image,text="")
        self.logo_label.grid(row=0,column=1,rowspan=2,padx=(22, 12),pady=14)
        # Nome do software
        self.label(head,"ENGUIA PLANING",font=("Arial", 25, "bold"),text_color=TEXT_WHITE).grid(row=0,column=0,sticky="sw",padx=22,pady=(9, 0))
        # Subtítulo
        self.label(head,"HIDRODINÂMICA & PROPULSÃO",font=("Arial", 14),text_color=TEXT_WHITE).grid(row=1,column=0,sticky="nw",padx=22,pady=(0, 9))
          
    def build_sidebar(self):
        side=ctk.CTkFrame(self,width=325,fg_color=SURFACE,corner_radius=0);side.grid(row=1,column=0,sticky='ns');side.grid_columnconfigure(0,weight=1);side.grid_rowconfigure(1,weight=1);side.grid_propagate(False)
        title=ctk.CTkFrame(side,fg_color='transparent');title.grid(row=0,column=0,sticky='ew',padx=22,pady=(10,4));self.label(title,'PARÂMETROS DE PROJETO',font=('Arial',16,'bold'),text_color=PRIMARY).pack(anchor='w')
        scroll=ctk.CTkScrollableFrame(side,fg_color=SURFACE,corner_radius=0);scroll.grid(row=1,column=0,sticky='nsew',padx=(9,3),pady=2);scroll.grid_columnconfigure(0,weight=1)
        box=ctk.CTkFrame(scroll,fg_color=INPUT_BG,border_width=1,border_color=BORDER,corner_radius=9);box.grid(row=0,column=0,sticky='ew',padx=3,pady=5);box.grid_columnconfigure(0,weight=1)
        self.label(box,'TIPO DE ANÁLISE',text_color=PRIMARY,font=('Arial',14,'bold')).grid(row=0,column=0,sticky='w',padx=10,pady=(8,3))
        ctk.CTkOptionMenu(box,values=[*PRESETS,'Personalizada'],variable=self.mode,command=self.select_preset,fg_color=SECONDARY,button_color=SECONDARY,width=240).grid(row=1,column=0,sticky='ew',padx=10,pady=3)
        ctk.CTkCheckBox(box,text='Savitsky (1964) · Obrigatório',state='disabled', checkbox_height=16, checkbox_width=16, width=23,variable=tk.BooleanVar(value=True),font=('Arial',12)).grid(row=2,column=0,sticky='w',padx=10,pady=4)
        for idx,k in enumerate(MODULES,3):
            check=ctk.CTkCheckBox(box,text=LABELS[k],variable=self.module_vars[k],command=self.toggle_module,font=('Arial',12),text_color=TEXT_PRIMARY,fg_color=SECONDARY,checkbox_width=16,checkbox_height=16,height=23);check.grid(row=idx,column=0,sticky='w',padx=10,pady=1);self.checkboxes[k]=check
        self.label(box,'Motor e cavitação dependem do propulsor.',font=('Arial',12),text_color=TEXT_SECONDARY,wraplength=245).grid(row=10,column=0,sticky='w',padx=10,pady=(3,8))
        for idx,(name,fields) in enumerate(GROUPS,1):
            group=ctk.CTkFrame(scroll,fg_color=SURFACE,border_width=1,border_color=BORDER,corner_radius=8);group.grid(row=idx,column=0,sticky='ew',padx=3,pady=4);group.grid_columnconfigure(0,weight=1)
            body=ctk.CTkFrame(group,fg_color='transparent');body.grid_columnconfigure((0,1),weight=1,uniform='fields');body.grid(row=1,column=0,sticky='ew',padx=6,pady=(0,6))
            info={'frame':group,'body':body,'open':idx<=2,'name':name,'keys':[k for k,_ in fields]}
            button=ctk.CTkButton(group,text=('▾ ' if info['open'] else '▸ ')+name,anchor='w',fg_color='transparent',text_color=PRIMARY,hover_color='#edf3f9',font=('Arial',12,'bold'),command=lambda a=info:self.toggle_group(a));button.grid(row=0,column=0,sticky='ew',padx=3,pady=3);info['button']=button
            for j,(key,label) in enumerate(fields):
                cell=ctk.CTkFrame(body,fg_color='transparent');cell.grid(row=j//2,column=j%2,sticky='ew',padx=3,pady=3);cell.grid_columnconfigure(0,weight=1)
                self.label(cell,label+(' *' if key in OPTIONAL_FIELDS else ''),font=('Arial',12),text_color=TEXT_SECONDARY).grid(row=0,column=0,sticky='w')
                ctk.CTkEntry(cell,textvariable=self.values[key],width=110,height=29,fg_color=INPUT_BG,border_color=BORDER,text_color=PRIMARY,font=('Arial',12)).grid(row=1,column=0,sticky='ew');self.field_widgets[key]=cell
            if not info['open']:body.grid_remove()
            self.groups.append(info)
        self.label(scroll,'* Campos opcionais. Use ponto ou vírgula decimal.',text_color=TEXT_SECONDARY,font=('Arial',12),wraplength=265).grid(row=len(GROUPS)+1,column=0,sticky='w',padx=6,pady=4)
        foot=ctk.CTkFrame(side,fg_color=SURFACE,corner_radius=0);foot.grid(row=2,column=0,sticky='ew',padx=12,pady=10);foot.grid_columnconfigure(0,weight=1)
        self.run_button=ctk.CTkButton(foot,text='Executar análise',command=self.run,fg_color=SECONDARY,font=('Arial',12,'bold'),height=35);self.run_button.grid(row=0,column=0,sticky='ew',padx=(0,6))
        ctk.CTkButton(foot,text='Restaurar', font=('Arial',12,'bold'),width=85,height=35,command=self.reset,fg_color=SURFACE,border_width=1,border_color=BORDER,text_color=SECONDARY,hover_color=BACKGROUND).grid(row=0,column=1)
            
    def build_main(self):
        main=ctk.CTkFrame(self,fg_color=BACKGROUND,corner_radius=0);main.grid(row=1,column=1,sticky='nsew',padx=16,pady=(10,6));main.grid_columnconfigure(0,weight=1);main.grid_rowconfigure(4,weight=1)
        heading=ctk.CTkFrame(main,fg_color='transparent');heading.grid(row=0,column=0,sticky='ew');heading.grid_columnconfigure(0,weight=1)
        self.label(heading,'ESTUDO DE DESEMPENHO HIDRODINÂMICO E PROPULSIVO',font=('Arial',20,'bold'),text_color=PRIMARY).grid(row=0,column=0,sticky='w')
        self.export_button=ctk.CTkButton(heading,text='↓ Exportar JSON',command=self.export,state='disabled',fg_color=SURFACE,hover_color='#e9f0f7',border_width=1,border_color=BORDER,text_color=SECONDARY);self.export_button.grid(row=0,column=1,rowspan=3,sticky='e',padx=(8,0))
        self.status=self.label(main,'',text_color=TEXT_SECONDARY,font=('Arial',12),wraplength=620);self.status.grid(row=1,column=0,sticky='ew',pady=(2,5))
        nav=ctk.CTkFrame(main,fg_color='transparent');nav.grid(row=2,column=0,sticky='ew',pady=(2,5))
        for j,name in enumerate(TABS):
            nav.grid_columnconfigure(j,weight=1);b=ctk.CTkButton(nav,text=name,width=92,height=34,corner_radius=6,command=lambda n=name:self.show_tab(n),fg_color=SURFACE,text_color=TEXT_SECONDARY,hover_color='#e6edf5',font=('Arial',14,'bold'));b.grid(row=0,column=j,sticky='ew',padx=2);self.nav_buttons[name]=b
        self.content=ctk.CTkFrame(main,fg_color='transparent');self.content.grid(row=4,column=0,sticky='nsew');self.content.grid_columnconfigure(0,weight=1);self.content.grid_rowconfigure(0,weight=1)
        for name in TABS:
            view=ctk.CTkScrollableFrame(self.content,fg_color=BACKGROUND,corner_radius=0);view.grid(row=0,column=0,sticky='nsew');view.grid_remove();view.grid_columnconfigure(0,weight=1);self.views[name]=view
        self.show_tab(TABS[0])
    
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
        self.generation+=1;self.last=None;self.result_data=None;self.rendered.clear();self.export_button.configure(state='disabled');self.status.configure(text='Configuração alterada. Clique em Calcular análise.',text_color=WARNING)
        for view in self.views.values():
            for child in view.winfo_children():child.destroy()
            self.label(view,'Aguardando cálculo.',text_color=TEXT_SECONDARY).pack(anchor='w',padx=12,pady=14)
    
    def reset(self):
        self.suspend=True
        for k,v in asdict(Inputs()).items():self.values[k].set('' if v is None else str(v))
        self.sweep.set(True);self.mode.set('Análise integrada');self.suspend=False;self.select_preset('Análise integrada')
        if not self.busy:self.run()
    
    def run(self):
        if self.busy:return
        m=self.modules();self.changed()
        try:p=parse_inputs({k:v.get() for k,v in self.values.items()},m)
        except ValueError as e:self.status.configure(text='Falha de cálculo: '+str(e),text_color=DANGER);return
        generation=self.generation;sweep=bool(self.sweep.get());self.busy=True;self.run_button.configure(state='disabled',text='Calculando…');self.status.configure(text='Processando os módulos selecionados…',text_color=SECONDARY)
        def worker():
            try:self.queue.put((generation,calculate(p,sweep=sweep,modules=m),None))
            except Exception as e:self.queue.put((generation,None,str(e)))
        Thread(target=worker,daemon=True).start()
    
    def poll(self):
        try:
            generation,data,error=self.queue.get_nowait();self.busy=False;self.run_button.configure(state='normal',text='Calcular análise')
            if generation==self.generation:
                if error:self.status.configure(text='Falha de cálculo: '+error,text_color=DANGER)
                else:self.apply_result(data)
        except Empty:pass
        self.after(60,self.poll)
    
    def apply_result(self,data):
        self.last=data;self.result_data=result_views(data);self.rendered.clear();self.export_button.configure(state='normal');self.status.configure(text='Cálculo concluído · '+data['verdict'],text_color=SUCCESS if data['verdict'].startswith('Atendimento') else DANGER if data['verdict'].startswith('Rever') else WARNING);
        self.render_tab(self.current_tab)

    def show_tab(self,name):
        self.current_tab=name
        for n,v in self.views.items():
            if n==name:v.grid()
            else:v.grid_remove()
            self.nav_buttons[n].configure(fg_color=SECONDARY if n==name else SURFACE,text_color=SURFACE if n==name else TEXT_SECONDARY,hover_color='#105887' if n==name else '#e6edf5')
        if self.result_data is not None:self.render_tab(name)

    def card(self,parent,title,subtitle=''):
        c=ctk.CTkFrame(parent,fg_color=SURFACE,border_color=BORDER,border_width=1,corner_radius=10)
        self.label(c,title,font=('Arial',15,'bold'),text_color=PRIMARY,wraplength=310).pack(anchor='w',fill='x',padx=13,pady=(11,0));
        if subtitle:self.label(c,subtitle,font=('Arial',11),text_color=TEXT_SECONDARY,wraplength=310,justify='left').pack(anchor='w',fill='x',padx=13,pady=(1,5))
        return c

    def table(self,parent,rows):
        frame=ctk.CTkFrame(parent,fg_color='transparent');frame.pack(fill='x',padx=12,pady=(4,10));frame.grid_columnconfigure(0,weight=1)
        for j,(key,value) in enumerate([('Parâmetro','Valor'),*rows]):
            f=('Arial',12,'bold') if j==0 else ('Arial',12)
            self.label(frame,str(key),font=f,wraplength=160,justify='left').grid(row=j*2,column=0,sticky='w',pady=0)
            self.label(frame,str(value),font=f,anchor='e',wraplength=160,justify='left').grid(row=j*2,column=1,sticky='e',pady=0,padx=(5,0))
            ctk.CTkFrame(frame,fg_color='#edf1f5',height=1,corner_radius=0).grid(row=j*2+1,column=0,columnspan=2,sticky='ew')
    

    def compact_parameters(self, parent, rows, hydrodynamic=False):
        # Mantém os valores formatados pelo ui_data, sem recalcular resultados.
        frame = ctk.CTkFrame(parent, fg_color='transparent')
        frame.pack(fill='x', padx=12, pady=(4, 10))
        for col in (0, 2):
            frame.grid_columnconfigure(col, weight=1, uniform='parameter')
        groups = [('', rows)]
        if hydrodynamic:
            groups = [('COEFICIENTES HIDRODINÂMICOS', rows[:4]),('GEOMETRIA MOLHADA', rows[4:8]),('ESCOAMENTO E ATRITO', rows[8:11]),('VERIFICAÇÃO DA SOLUÇÃO', rows[11:])]
        r = 0
        for title, items in groups:
            if not items:
                continue
            if title:
                self.label(frame, title, font=('Arial', 12, 'bold'),
                           text_color=PRIMARY, fg_color=SECTION_BG,
                           height=24).grid(row=r, column=0, columnspan=4,
                                           sticky='ew', pady=(5, 2))
                r += 1
            j = 0
            while j < len(items):
                key, value = items[j]
                wide = str(key) in ('Domínio', 'Classificação')
                if wide:
                    self.label(frame, str(key), font=('Arial', 12), height=22).grid(row=r, column=0, sticky='w', padx=3)
                    self.label(frame, str(value), font=('Arial', 12, 'bold'), height=22, wraplength=260, justify='right', anchor='e').grid(row=r, column=1, columnspan=3, sticky='ew', padx=3)
                    j += 1
                else:
                    for col in (0, 2):
                        if j >= len(items) or str(items[j][0]) in ('Domínio', 'Classificação'):
                            break
                        key, value = items[j]
                        self.label(frame, str(key), font=('Arial', 12), height=22, wraplength=110, justify='left').grid(row=r, column=col, sticky='w', padx=(3, 4), pady=1)
                        self.label(frame, str(value), font=('Arial', 12, 'bold'), height=22, anchor='e').grid(row=r, column=col+1, sticky='e', padx=(2, 8), pady=1)
                        j += 1
                r += 1
                ctk.CTkFrame(frame, fg_color=BORDER, height=1, corner_radius=0).grid(row=r, column=0, columnspan=4, sticky='ew')
                r += 1

    def check_rows(self, parent, checks, columns=1):
        frame = ctk.CTkFrame(parent, fg_color='transparent')
        frame.pack(fill='x', padx=12, pady=(4, 8))

        for col in range(columns):
            frame.grid_columnconfigure(col * 2, weight=1)

        for j, c in enumerate(checks):
            row = j // columns
            col = (j % columns) * 2
            ok = c['ok']
            color = SUCCESS if ok is True else DANGER if ok is False else WARNING
            label = (
                'Atende' if ok is True else
                'Rever' if ok is False else
                'Indeterminado'
            )
            bg = (
                '#e8f5ec' if ok is True else
                '#fff0ed' if ok is False else
                '#fff2df'
            )

            self.label(
                frame,
                c['label'],
                font=('Arial', 11),
                wraplength=170,
                justify='left'
            ).grid(
                row=row,
                column=col,
                sticky='w',
                padx=(0, 5),
                pady=2
            )

            self.label(
                frame,
                label,
                font=('Arial', 11, 'bold'),
                text_color=color,
                fg_color=bg,
                corner_radius=4,
                anchor='center'
            ).grid(
                row=row,
                column=col + 1,
                sticky='e',
                padx=(5, 15),
                pady=2
            )
   
    def render_cavitation(self, parent, spec):
        # Usa os dados originais do cálculo, sem alterar ui_data.py.
        data = (self.last or {}).get('cavitation') or {}
        inputs = (self.last or {}).get('inputs') or {}
        rows = dict(spec.get('rows', []))
        status = str(data.get('status', rows.get('Resultado', 'Indeterminado')))
        status_color = (SUCCESS if status.strip().lower() == 'atende'
                        else WARNING if status.strip().lower() in ('indeterminado', '—')
                        else DANGER)
        band = ctk.CTkFrame(parent, fg_color='transparent')
        band.pack(fill='x', padx=12, pady=(2, 5))
        self.label(band, 'Resultado', font=('Arial', 12),
                   text_color=TEXT_SECONDARY).pack(side='left')
        self.label(band, status.upper(), font=('Arial', 12, 'bold'),
                   text_color=status_color).pack(side='right')

        grid = ctk.CTkFrame(parent, fg_color='transparent')
        grid.pack(fill='x', padx=9, pady=0)
        grid.grid_columnconfigure((0, 1), weight=1, uniform='cavitation')
        parameters = [
            ('Coef. de cavitação (σ)', data.get('sigma'), 5, '', 'σ'),
            ('Imersão da ponta', data.get('hmin'), 4, ' m', 'Imersão da ponta'),
            ('Carregamento (τc)', data.get('tau'), 5, '', 'τc'),
            ('Limite de carregamento (τc)', data.get('limit'), 5, '', 'Limite τc'),
            ('AE/A₀ atual', inputs.get('ear'), 4, '', 'AE/A0 atual'),
            ('AE/A₀ mínima estimada', data.get('ear_min'), 4, '', 'AE/A0 mínimo estimado'),
        ]
        for j, (name, value, decimals, unit, key) in enumerate(parameters):
            cell = ctk.CTkFrame(grid, fg_color=INPUT_BG, corner_radius=3)
            cell.grid(row=j//2, column=j%2, sticky='nsew', padx=3, pady=2)
            self.label(cell, name, font=('Arial', 11), text_color=TEXT_SECONDARY,
                       wraplength=165, justify='left').pack(anchor='w', padx=7, pady=(3, 0))
            display = fmt(value, decimals)
            display = display + unit if display != '—' else str(rows.get(key, '—'))
            self.label(cell, display, font=('Arial', 15, 'bold'),
                       text_color=PRIMARY).pack(anchor='w', padx=7, pady=(0, 3))

        tau, limit = data.get('tau'), data.get('limit')
        if (isinstance(tau, (int, float)) and isinstance(limit, (int, float))
                and isfinite(tau) and isfinite(limit) and tau >= 0 and limit > 0):
            utilization = tau / limit
            if not isfinite(utilization):
                return
            color = DANGER if utilization > 1 else WARNING if utilization >= .9 else SUCCESS
            band = ctk.CTkFrame(parent, fg_color='transparent')
            band.pack(fill='x', padx=12, pady=(5, 0))
            self.label(band, 'Utilização do limite', font=('Arial', 12)).pack(side='left')
            self.label(band, fmt(utilization*100, 2)+'%', font=('Arial', 12, 'bold'),
                       text_color=color).pack(side='right')
            bar = ctk.CTkProgressBar(parent, height=7, corner_radius=2,
                                     fg_color=SECTION_BG, progress_color=color)
            bar.pack(fill='x', padx=12, pady=3)
            bar.set(min(utilization, 1))
            footer = ctk.CTkFrame(parent, fg_color='transparent')
            footer.pack(fill='x', padx=12, pady=(0, 7))
            self.label(footer, 'Margem de carregamento', font=('Arial', 12),
                       text_color=TEXT_SECONDARY).pack(side='left')
            self.label(footer, fmt((1-utilization)*100, 2)+'%', font=('Arial', 12, 'bold'),
                       text_color=color).pack(side='right')

    def render_card(self,parent,spec):
        c=self.card(parent,spec['title'],spec['subtitle']);kind=spec['kind']
        if kind == 'chart':
            Plot(c, spec).pack(fill='both',expand=True,padx=8,pady=5)
        if kind=='parts':
            for j,(name,v) in enumerate(spec['parts']):
                p=v/spec['total'];r=ctk.CTkFrame(c,fg_color='transparent');r.pack(fill='x',padx=13,pady=(5,2));self.label(r,name,font=('Arial',12)).pack(side='left');self.label(r,fmt(v)+' N · '+fmt(p*100,1)+'%',font=('Arial',12,'bold')).pack(side='right');bar=ctk.CTkProgressBar(c,progress_color=PALETTE[j],fg_color='#edf1f5',height=8);bar.pack(fill='x',padx=13,pady=(0,5));bar.set(max(0,min(1,p)))
            self.label(c,'Soma: '+fmt(spec['total'])+' N',text_color=TEXT_SECONDARY,font=('Arial',12)).pack(anchor='w',padx=13,pady=8)
        if spec['title'] == 'VERIFICAÇÃO DE CAVITAÇÃO' or kind == 'cavitation':
            self.render_cavitation(c, spec)
        elif spec.get('rows'):
            if spec['title'].upper() in ('SOLUÇÃO HIDRODINÂMICA', 'ESTABILIDADE DINÂMICA'):
                self.compact_parameters(c, spec['rows'], hydrodynamic=spec['title'].upper() == 'SOLUÇÃO HIDRODINÂMICA')
            else:
                self.table(c, spec['rows'])
        if kind == 'checks':
            columns = 2 if spec['title'] == 'VERIFICAÇÕES DE PROJETO' else 1
        if kind == 'checks':
            self.check_rows(
                c, spec['checks'],
                columns=2 if spec['title'] == 'VERIFICAÇÕES DE PROJETO' else 1
            )
        return c
    
    def render_tab(self,name):
        if name in self.rendered:return
        v=self.views[name]
        for child in v.winfo_children():child.destroy()
        d=self.result_data[name];row=0
        if d.get('kpis'):
            band=ctk.CTkFrame(v,fg_color='transparent');band.pack(fill='x',pady=(5,7));cols=2 if self.winfo_width()<1250 else len(d['kpis'])
            for j in range(cols):band.grid_columnconfigure(j,weight=1,uniform='kpi')
            for j,(title,value,unit,sub) in enumerate(d['kpis']):
                c=ctk.CTkFrame(band,fg_color=SURFACE,border_width=1,border_color=BORDER,corner_radius=9);c.grid(row=j//cols,column=j%cols,sticky='nsew',padx=3,pady=3);self.label(c,title,font=('Arial',12),text_color=TEXT_SECONDARY,wraplength=160,justify='left').pack(anchor='w',padx=10,pady=(10,0));self.label(c,value+' '+unit,font=('Arial',21,'bold'),text_color=PRIMARY).pack(anchor='w',padx=10);self.label(c,sub,font=('Arial',10),text_color=TEXT_SECONDARY,wraplength=155).pack(anchor='w',padx=10,pady=(0,10))
        grid=ctk.CTkFrame(v,fg_color='transparent');grid.pack(fill='x');cols=1 if self.winfo_width()<1130 else 2
        for j in range(cols):grid.grid_columnconfigure(j,weight=1,uniform='result')
        for j,s in enumerate(d['cards']):
            compact = s['title'].upper() in ('VERIFICAÇÃO DE CAVITAÇÃO', 'SOLUÇÃO HIDRODINÂMICA', 'ESTABILIDADE DINÂMICA') or s['kind'] == 'cavitation'
            self.render_card(grid,s).grid(row=j//cols,column=j%cols,sticky='new' if compact else 'nsew',padx=4,pady=5)
        if not d['cards']:self.label(v,'Módulo não avaliado.',text_color=TEXT_SECONDARY).pack(anchor='w',padx=10,pady=12)
        self.rendered.add(name)
    
    def export(self):
        if self.last is None:return
        path=filedialog.asksaveasfilename(parent=self,title='Exportar memorial de cálculo',defaultextension='.json',initialfile='EnguiaPlaning_resultados.json',filetypes=[('JSON','*.json')])
        if not path:return
        try:Path(path).write_text(json.dumps(dict(self.last,interface_version='2.1-desktop',software_version='1.0.0'),ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
        except (OSError,ValueError) as e:messagebox.showerror('Exportação',str(e),parent=self);return
        self.status.configure(text='Memorial exportado: '+Path(path).name,text_color=SUCCESS)

if __name__=='__main__':
    EnguiaPlaning().mainloop()
