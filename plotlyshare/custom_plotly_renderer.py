import plotly.io as pio
import webbrowser
import requests
from datetime import datetime
from wonderwords import RandomWord
from typing import List
from rich import print as richprint
import os

# # no / at end
base_url = 'https://plotlyshare.pages.dev'
if (custom_url := os.getenv('PLOTLYSHARE_BASE_URL')) is not None:
	base_url = custom_url

def test_connection(uid: str, cli_token: str):
	r = requests.get(f'{base_url}/api/auth/ping_cli?user={uid}', headers={'Authorization': f'Bearer {cli_token}'})
	# import ipdb; ipdb.set_trace()
	if r.status_code == 200:
		if r.text == "Hello from PlotlyShare on cloudflare! 🌥":
			return True, 'Connected, Message Received: ' + r.text
	elif r.status_code == 401:
		return False, "Bad CLI Token provided, please run the setup script again with a correct one."
	else:
		r.raise_for_status()
	print(f"text `{r.text}`", r.status_code)
	return False, "Unknown error occured, please run this setup script again. "

def open_url_in_browser(url, using=None, new=0, autoraise=True):
	"""
	Displays the uploaded plot in a web browser.

	Parameters
	----------
	url: str
		URL of uploaded plot
	using, new, autoraise:
		See docstrings in webbrowser.get and webbrowser.open
	"""
	browser = None

	if using is None:
		browser = webbrowser.get(None)
	else:
		if not isinstance(using, tuple):
			using = (using,)
		for browser_key in using:
			try:
				browser = webbrowser.get(browser_key)
				if browser is not None:
					break
			except webbrowser.Error:
				pass

		if browser is None:
			raise ValueError("Can't locate a browser with key in " + str(using))

	browser.open(url, new=new, autoraise=autoraise)

def ordinal(n): # converting dates to 1st etc
	return str(n)+("th" if 4<=n%100<=20 else {1:"st",2:"nd",3:"rd"}.get(n%10, "th"))


class Collection:
	def __init__(self, name: str, collid: str, members: List[str]):
		self.name = name
		self.collid = collid
		self.members = members
		# !!! No subcollections from cli
		# self.subcollections = subcollections

	def add_plot(self, plotid):
		self.members.append(plotid)

class PlotlyShareRenderer(pio.base_renderers.ExternalRenderer):
	"""
	Renderer to upload interactive figures to plotlyshare.

	This can also open a new browser window or tab when the
	show function is called on a figure (controllable by option `open_browser_after_upload`).
	"""

	def __init__(
		self,
		plotlyshare_config,
		config=None,
		auto_play=False,
		using=None,
		new=0,
		autoraise=True,
		post_script=None,
		animation_opts=None,
	):
		self.config = config
		self.plotlyshare_config = plotlyshare_config
		self.auto_play = auto_play
		self.using = using
		self.new = new
		self.autoraise = autoraise
		self.post_script = post_script
		self.animation_opts = animation_opts

		self.base_url = base_url
		self.auth_header = {'Authorization': f"Bearer {plotlyshare_config['CLI_TOKEN']}"}
		self.uid = plotlyshare_config['UID']
		self.open_browser = plotlyshare_config['open_browser_after_upload']
		self.plot_name = None
		self.w = RandomWord()

	# TODO: add function set_default() which sets plotlyshare as default renderer (maybe unset_defafult() also)

	def render(self, fig):
		# fig is a dict

		plot_data = pio.to_json(fig, engine='auto') # prefer orjson
		assert plot_data is not None, "Plotly did not send a renderable plot."

		# TODO: add readme about config option
		# import ipdb; ipdb.set_trace()
		if self.plotlyshare_config.get('optimize_template', False):
			# ! pio only lazily loads templates so can't iterate over .items - weird
			matches_base_template = [name for name in pio.templates.keys() if fig['layout']['template'] == pio.templates[name].to_plotly_json()]
			if len(matches_base_template) == 1:
				import json
				plot_dict = json.loads(plot_data)
				plot_dict['layout']['template'] = matches_base_template[0]
				plot_data = json.dumps(plot_dict)

		data = {'plot_data': plot_data}
		now = datetime.now()
		
		if self.plot_name:
			data['name'] = self.plot_name
		else:
			data['name'] = f"{self.w.word(include_categories=['adjective'], word_max_length=10)} {self.w.word(include_categories=['noun'], word_max_length=10)}"
			data['name'] += f" {ordinal(now.day)} {now.strftime('%b')}"

		data['timestamp'] = str(now.timestamp()).split('.')[0]
		data['time'] = 	now.astimezone().strftime('%Y-%m-%dT%H:%M:%S%z') # seconds since epoch and timezone

		r = requests.post(self.base_url+'/api/upload?user='+self.uid, data=data, headers=self.auth_header)
		if not r.ok:
			richprint(f"[bold on magenta] PlotlyShare: [/] [red]The server sent an error response[/]")
			r.raise_for_status()

		# print(r.content)
		res = r.json()
		plot_url = self.base_url+'#/plot/'+res['key']
		richprint(f"[bold on magenta] PlotlyShare: [/] New plot [cyan italic]{data['name']}[/]", end='')
		# hacky but it works, idk why the whole thing in richprint has issues
		print(f" created at {plot_url} of size {res['sent_bytes']/1024 :.2f}kB")

		if self.open_browser:
			open_url_in_browser(plot_url, self.using, self.new, self.autoraise)

		# Reset plot name to check if passed next time
		self.plot_name = None


	# def start_collection(self, name) -> Collection:
	# 	collid = random