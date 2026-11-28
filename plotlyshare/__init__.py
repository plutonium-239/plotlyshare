from plotlyshare.custom_plotly_renderer import PlotlyShareRenderer
import json
import os, sys

dir_path = os.path.expanduser('~/.config/plotlyshare')
config_file_path = f'{dir_path}/config.json'

found_config = os.path.exists(config_file_path)
if found_config:
	try:
		with open(config_file_path) as f:
			config = json.load(f)
	except:
		config = {'setup_done': False}
else:
	config = {'setup_done': False}

if not found_config or not config['setup_done']:
	from rich import print as richprint
	richprint("[bold red]Config file not found, run [reverse]python -m plotlyshare setup[/reverse].[/bold red]")
else:
	import plotly.io as pio
	pio.renderers['plotlyshare'] = PlotlyShareRenderer(config, {})