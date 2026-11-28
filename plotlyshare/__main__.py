import os, sys, json
import time
from rich import console, pretty
from plotlyshare.custom_plotly_renderer import test_connection

# piped stdout on windows defaults to legacy codepage cp1252, which crashes on emojis
for stream in (sys.stdout, sys.stderr):
	if stream is not None and hasattr(stream, 'reconfigure'):
		stream.reconfigure(encoding='utf-8', errors='replace')

allowed_commands = ['setup', 'test', 'config', 'show_config']
assert len(sys.argv) == 2, f'Please give only one argument out of {allowed_commands}'
command = sys.argv[1]
assert command in allowed_commands, f'Given command not in {allowed_commands}'

dir_path = os.path.expanduser('~/.config/plotlyshare')
os.makedirs(dir_path, exist_ok=True)
config_file_path = f'{dir_path}/config.json'

if os.path.exists(config_file_path):
	with open(config_file_path) as f:
		old_config = json.load(f)
else:
	old_config = {'setup_done': False}

if command == 'setup':
	if old_config.get('setup_done'):
		print('Previous setup detected, printing and resetting.')
		pretty.pprint(old_config)

	config = {}
	config['optimize_template'] = True

	c = console.Console()

	c.print('''
	[italic magenta]PlotlyShare v2 (🚀->⛅ ) setup in progress[/italic magenta]

	Log in to https://plotlyshare.pages.dev 

	Click on your profile icon, here you will see a "CLI Token" section, copy the shown token

	Enter that value for the "CLI_TOKEN" here:
	''')
	time.sleep(0.5)
	uid_and_token = c.input('[bold #FF84AC] CLI_TOKEN: [/bold #FF84AC]')
	if len(uid_and_token.split('//')) != 2:
		c.print('[bold red]Setup failed:[/bold red]\nBad token, make sure you copied it correctly.')
		exit(1)
	config['UID'], config['CLI_TOKEN'] = uid_and_token.split('//')
	pref_open_browser = c.input(r'[italic #FF84AC] Would you like to open the plot in a browser after plotting? (default: yes) (\[y]/n) [/italic #FF84AC]')
	if pref_open_browser.lower() in ['n', 'no']:
		config['open_browser_after_upload'] = False
	else:
		config['open_browser_after_upload'] = True

	with c.status('Testing credentials...', spinner='shark'):
		passed, display = test_connection(config['UID'], config['CLI_TOKEN'])

		if passed:
			config['setup_done'] = True

			with open(config_file_path, 'w') as f:
				json.dump(config, f, indent=4)

			c.print('[bold green]Setup completed!🚀[/bold green]')
			c.print(f'Your config has been saved to {config_file_path}')
		else:
			c.print('[bold red]Setup failed:[/bold red]\n'+display)
elif command == 'test':
	c = console.Console()
	assert all(key in old_config for key in ['setup_done', 'UID', 'CLI_TOKEN']), "Your config is [bold red]missing some keys[/], please run [bold white on deep_pink3]python -m plotlyshare setup[/] again."
	if old_config.get('setup_done'):
		with c.status('Testing credentials...', spinner='shark'):
			passed, display = test_connection(old_config['UID'], old_config['CLI_TOKEN'])

			if passed:
				old_config['setup_done'] = True
				c.print('[bold green]It works!🚀[/bold green]')
			else:
				c.print('[bold red]There was an error:[/bold red]\n'+display)
	else:
		c.print('Please run [bold white on deep_pink3]python -m plotlyshare setup[/] first')
elif command == 'show_config':
	print(f'plotlyshare config saved at {config_file_path}:')
	pretty.pprint(old_config)
elif command == 'config':
	print(f'plotlyshare config saved at {config_file_path}:')
	pretty.pprint(old_config)
	if editor := os.environ.get('EDITOR'):
		print(f'Trying to open editor {editor}')
		import subprocess
		subprocess.run(args=[editor, config_file_path])
	else:
		print('No editor configured, set the EDITOR environment variable to edit the config.')