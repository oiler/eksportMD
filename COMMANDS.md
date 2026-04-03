To use with your real notes:

`mkdir enex`

copy your .enex files into enex/

then run, where ./vault is your desired output folder
`uv run convert.py --input ./enex --output ./vault`

if you want to limit the output, use the --limit param
`uv run convert.py --input ./enex --output ./vault --limit 3`

Open vault/ in Obsidian or move your files into your vault folder and inspect. 

You can tune preprocess_enml() in convert.py if you want to adjust any formatting. 
