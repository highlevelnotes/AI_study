from openai import OpenAI
from dotenv import load_dotenv
import os
import json
import streamlit as st
from datetime import datetime
import pytz
import yfinance as yf

load_dotenv()
api_key = os.getenv('OPENAI_API_KEY')

client = OpenAI(api_key=api_key)

tools = [
    {
        'type': 'function',
        'function': {
            'name': 'get_current_time',
            'description': '해당 타임존의 날짜와 시간을 반환합니다.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'timezone': {
                        'type': 'string',
                        'description': '현재 날짜와 시간을 반환할 타임존을 입력하세요. (예: Asia/Seoul)'
                    }
                },
                'required': ['timezone']
            }
        }
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_yf_stock_info',
            'description': '해당 종목의 Yahoo finance 정보를 반환합니다.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'ticker': {
                        'type': 'string',
                        'description': 'Yahoo Finance 정보를 반환할 종목의 티커를 입력하세요. (예: AAPL)',
                    }
                },
                'required': ['ticker']
            }
        }
    }
]

def get_yf_stock_info(ticker: str):
    stock = yf.Ticker(ticker)
    info = stock.info
    print(info)
    return str(info)

def get_ai_response(messages, tools=None):
    response = client.chat.completions.create(
        model='gpt-4o',
        messages=messages,
        tools=tools,
    )
    return response

def get_current_time(timezone: str='Asia/Seoul'):
    tz = pytz.timezone(timezone)
    now = datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')
    now_timezone = f'{now} {timezone}'
    print(now_timezone)
    return now_timezone

st.title('Chatbot')

if 'messages' not in st.session_state:
    st.session_state['messages'] = [
        {'role': 'system', 'content': '너는 사용자를 도와주는 상담사야.'}
    ]

for msg in st.session_state.messages:
    if msg['role'] == 'assistant' or msg['role'] == 'user':    
        st.chat_message(msg['role']).write(msg['content'])

if user_input := st.chat_input():
    st.session_state.messages.append({'role': 'user', 'content': user_input})
    st.chat_message('user').write(user_input)

    ai_response = get_ai_response(st.session_state.messages, tools=tools)
    print(ai_response)
    ai_message = ai_response.choices[0].message
    tool_calls = ai_message.tool_calls
    if tool_calls:
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            tool_call_id = tool_call.id
            arguments = json.loads(tool_call.function.arguments)

            if tool_name == 'get_current_time':
                st.session_state.messages.append({
                    'role': 'function',
                    'tool_call_id': tool_call_id,
                    'name': tool_name,
                    'content': get_current_time(timezone=arguments['timezone'])
                })
            elif tool_name == 'get_yf_stock_info':
                st.session_state.messages.append({
                    'role': 'function',
                    'tool_call_id': tool_call_id,
                    'name': tool_name,
                    'content': get_yf_stock_info(ticker=arguments['ticker'])
                })

        st.session_state.messages.append({'role': 'system', 'content': '이제 주어진 결과를 바탕으로 답변할 차례다.'})
        ai_response = get_ai_response(st.session_state.messages)
        ai_message = ai_response.choices[0].message

    st.session_state.messages.append({
        'role': 'assistant',
        'content': ai_message.content
    })
    
    print('AI\t: ' + ai_message.content)
    st.chat_message('assistant').write(ai_message.content)
    