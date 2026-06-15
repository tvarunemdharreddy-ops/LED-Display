# ============================================================
#  Task 3 — LED Matrix / 7-Segment Display
#  Tech: Python, Flask
#  Simulates: Raspberry Pi + HT16K33 I2C 7-Segment Display
#  Features: Scrolling text, sensor data display, brightness
#            control, mode switching, live web dashboard
# ============================================================

from flask import Flask, render_template, jsonify, request
import time, math, random, datetime

app = Flask(__name__)

SEG7 = {
    '0':{'a':1,'b':1,'c':1,'d':1,'e':1,'f':1,'g':0},
    '1':{'a':0,'b':1,'c':1,'d':0,'e':0,'f':0,'g':0},
    '2':{'a':1,'b':1,'c':0,'d':1,'e':1,'f':0,'g':1},
    '3':{'a':1,'b':1,'c':1,'d':1,'e':0,'f':0,'g':1},
    '4':{'a':0,'b':1,'c':1,'d':0,'e':0,'f':1,'g':1},
    '5':{'a':1,'b':0,'c':1,'d':1,'e':0,'f':1,'g':1},
    '6':{'a':1,'b':0,'c':1,'d':1,'e':1,'f':1,'g':1},
    '7':{'a':1,'b':1,'c':1,'d':0,'e':0,'f':0,'g':0},
    '8':{'a':1,'b':1,'c':1,'d':1,'e':1,'f':1,'g':1},
    '9':{'a':1,'b':1,'c':1,'d':1,'e':0,'f':1,'g':1},
    'A':{'a':1,'b':1,'c':1,'d':0,'e':1,'f':1,'g':1},
    'B':{'a':0,'b':0,'c':1,'d':1,'e':1,'f':1,'g':1},
    'C':{'a':1,'b':0,'c':0,'d':1,'e':1,'f':1,'g':0},
    'D':{'a':0,'b':1,'c':1,'d':1,'e':1,'f':0,'g':1},
    'E':{'a':1,'b':0,'c':0,'d':1,'e':1,'f':1,'g':1},
    'F':{'a':1,'b':0,'c':0,'d':0,'e':1,'f':1,'g':1},
    'H':{'a':0,'b':1,'c':1,'d':0,'e':1,'f':1,'g':1},
    'I':{'a':0,'b':0,'c':0,'d':0,'e':1,'f':1,'g':0},
    'L':{'a':0,'b':0,'c':0,'d':1,'e':1,'f':1,'g':0},
    'O':{'a':1,'b':1,'c':1,'d':1,'e':1,'f':1,'g':0},
    'P':{'a':1,'b':1,'c':0,'d':0,'e':1,'f':1,'g':1},
    'S':{'a':1,'b':0,'c':1,'d':1,'e':0,'f':1,'g':1},
    'U':{'a':0,'b':1,'c':1,'d':1,'e':1,'f':1,'g':0},
    'r':{'a':0,'b':0,'c':0,'d':0,'e':1,'f':0,'g':1},
    'n':{'a':0,'b':0,'c':1,'d':0,'e':1,'f':0,'g':1},
    'o':{'a':0,'b':0,'c':1,'d':1,'e':1,'f':0,'g':1},
    't':{'a':0,'b':0,'c':0,'d':1,'e':1,'f':1,'g':1},
    'u':{'a':0,'b':0,'c':1,'d':1,'e':1,'f':0,'g':0},
    '-':{'a':0,'b':0,'c':0,'d':0,'e':0,'f':0,'g':1},
    '_':{'a':0,'b':0,'c':0,'d':1,'e':0,'f':0,'g':0},
    ' ':{'a':0,'b':0,'c':0,'d':0,'e':0,'f':0,'g':0},
}

display_state = {
    'digits':['8','8','8','8'],
    'segments':[{} for _ in range(4)],
    'colon':False,'brightness':0.8,'power':True,
    'mode':0,'mode_name':'Clock','scroll_text':'',
    'scroll_pos':0,'custom_msg':'','color':'#ff4400',
    'blink':False,'messages':[],'start_time':time.time()
}

def get_sensor_data():
    now=datetime.datetime.now(); hour=now.hour+now.minute/60
    return {
        'TEMP':round(25+8*math.sin((hour-8)*math.pi/12)+random.uniform(-0.5,0.5),1),
        'HUMD':round(60+15*math.cos((hour-14)*math.pi/12)+random.uniform(-1,1),1),
        'LIGHT':random.randint(200,900),'CO2':random.randint(380,500),
        'VOLT':round(random.uniform(4.9,5.1),2),
    }

MODES=[
    {'name':'Clock','key':None},{'name':'Temperature','key':'TEMP'},
    {'name':'Humidity','key':'HUMD'},{'name':'Light','key':'LIGHT'},
    {'name':'CO2','key':'CO2'},{'name':'Voltage','key':'VOLT'},
    {'name':'Custom Msg','key':None},{'name':'Scroll Text','key':None},
]

def get_char_segs(ch):
    ch=str(ch).upper()
    return SEG7.get(ch,SEG7[' ']).copy()

def format_display(text):
    return list(str(text)[:4].ljust(4,' '))

def update_display():
    state=display_state; sensors=get_sensor_data()
    mode=state['mode']; now=datetime.datetime.now()
    if not state['power']:
        state['digits']=[' ',' ',' ',' ']
        for i in range(4): state['segments'][i]=get_char_segs(' ')
        return state
    mode_info=MODES[mode%len(MODES)]
    state['mode_name']=mode_info['name']
    if mode_info['name']=='Clock':
        h=now.strftime('%H'); m=now.strftime('%M')
        chars=[h[0],h[1],m[0],m[1]]; state['colon']=(now.second%2==0)
    elif mode_info['key'] in sensors:
        val=sensors[mode_info['key']]
        if isinstance(val,int):
            raw=('E'+str(val//1000)) if val>9999 else str(val).rjust(4,'0')
        else:
            raw=f'{val:.1f}'
        chars=format_display(raw); state['colon']=False
    elif mode_info['name']=='Custom Msg':
        chars=format_display((state['custom_msg'] or 'HELL')[:4]); state['colon']=False
    elif mode_info['name']=='Scroll Text':
        text='    '+(state['scroll_text'] or 'HELLO WORLD')+'    '
        pos=state['scroll_pos']%len(text)
        slice4=(text+text)[pos:pos+4]
        chars=list(slice4[:4]); state['scroll_pos']=(state['scroll_pos']+1)%len(text)
        state['colon']=False
    else:
        chars=[' ',' ',' ',' ']; state['colon']=False
    state['digits']=chars
    for i,ch in enumerate(chars): state['segments'][i]=get_char_segs(ch)
    ts=now.strftime('%H:%M:%S')
    entry={'time':ts,'mode':state['mode_name'],'display':''.join(chars),'colon':state['colon']}
    state['messages'].insert(0,entry)
    if len(state['messages'])>50: state['messages']=state['messages'][:50]
    return state

@app.route('/')
def index(): return render_template('dashboard.html')

@app.route('/api/display')
def api_display():
    state=update_display(); sensors=get_sensor_data()
    return jsonify({
        'digits':state['digits'],'segments':state['segments'],
        'colon':state['colon'],'brightness':state['brightness'],
        'power':state['power'],'mode':state['mode'],'mode_name':state['mode_name'],
        'color':state['color'],'blink':state['blink'],
        'uptime':int(time.time()-state['start_time']),
        'messages':state['messages'][:15],'sensors':sensors,
        'time':datetime.datetime.now().strftime('%H:%M:%S'),
    })

@app.route('/api/mode',methods=['POST'])
def api_mode():
    action=request.json.get('action','next')
    if action=='next': display_state['mode']=(display_state['mode']+1)%len(MODES)
    elif action=='prev': display_state['mode']=(display_state['mode']-1)%len(MODES)
    elif action=='set': display_state['mode']=int(request.json.get('index',0))
    return jsonify({'mode':display_state['mode'],'mode_name':MODES[display_state['mode']]['name']})

@app.route('/api/brightness',methods=['POST'])
def api_brightness():
    val=float(request.json.get('value',0.8))
    display_state['brightness']=max(0.1,min(1.0,val))
    return jsonify({'brightness':display_state['brightness']})

@app.route('/api/power',methods=['POST'])
def api_power():
    display_state['power']=not display_state['power']
    return jsonify({'power':display_state['power']})

@app.route('/api/color',methods=['POST'])
def api_color():
    display_state['color']=request.json.get('color','#ff4400')
    return jsonify({'color':display_state['color']})

@app.route('/api/message',methods=['POST'])
def api_message():
    msg_type=request.json.get('type','custom')
    text=request.json.get('text','').upper()
    if msg_type=='custom':
        display_state['custom_msg']=text[:4]; display_state['mode']=6
    else:
        display_state['scroll_text']=text; display_state['scroll_pos']=0; display_state['mode']=7
    return jsonify({'status':'ok','text':text})

@app.route('/api/fill',methods=['POST'])
def api_fill():
    val=request.json.get('value',1)
    for i in range(4): display_state['segments'][i]={s:val for s in 'abcdefg'}
    display_state['digits']=['8' if val else ' ']*4
    return jsonify({'status':'ok'})

if __name__=='__main__':
    print("="*55)
    print("  LED DISPLAY SYSTEM — Web Simulator")
    print("  Hardware: Raspberry Pi + HT16K33 Seg7x4")
    print("="*55)
    print("  Open browser: http://127.0.0.1:5000")
    print("="*55)
    app.run(debug=True,host='0.0.0.0',port=5000)