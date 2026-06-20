import asyncio

from aiogram import F
from aiogram.dispatcher.event.handler import FilterObject

f = F.data == 'checkout'
print(type(f))
fo = FilterObject(f)
print(type(fo.callback), fo.callback)
print('callable', callable(fo.callback))
print('awaitable', fo.awaitable)

class DummyCall:
    data = 'checkout'

async def main():
    result = await fo.call(DummyCall())
    print('result:', result)

asyncio.run(main())
