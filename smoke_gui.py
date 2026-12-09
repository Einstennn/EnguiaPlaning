from app import EnguiaPlaning
from model import Inputs, calculate
from ui_data import TABS, preset


def main():
    app=EnguiaPlaning(auto_run=False)
    try:
        app.update_idletasks();app.update()
        app.apply_result(calculate(Inputs(),sweep=True));app.update()
        assert app.export_button.cget('state')=='normal'
        for tab in TABS:
            app.show_tab(tab);app.update()
        app.select_preset('Savitsky (1964)');app.update()
        assert app.last is None and app.export_button.cget('state')=='disabled'
        assert app.modules()==preset('Savitsky (1964)')
        assert not app.field_widgets['motor_hp'].winfo_manager()
        assert app.checkboxes['motor'].cget('state')=='disabled'
        app.values['loa'].set('');app.values['lwl'].set('');app.values['draft'].set('');app.values['motor_hp'].set('inválido')
        app.sweep.set(False);app.run()
        # Event loop keeps UI responsive while worker runs.
        import time
        until=time.monotonic()+30
        while app.busy and time.monotonic()<until:
            app.update();time.sleep(.025)
        assert not app.busy and app.last is not None
        assert app.last['savitsky']['geometry_valid'] is None
        assert 'propeller' not in app.last
        app.values['beam'].set('');app.run();app.update()
        assert 'Falha de cálculo' in app.status.cget('text')
        print('Teste gráfico concluído.')
    finally:app.destroy()

if __name__=='__main__':main()
