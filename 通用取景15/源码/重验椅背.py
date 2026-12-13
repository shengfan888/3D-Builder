from 调度 import BASE15,execute,read
root=BASE15/'原创模型'/'木椅修订'
poses=read(root/'poses.json')
poses.update(read(BASE15/'画面'/'过渡'/'poses.json'))
targets={k:pose[1:] for k,pose in poses.items() if pose[0]=='seat' and k not in ['seat6','seat7','seat8','seat9']}
assert len(targets)==11
execute('chair','补位.py',{'seat.blend':root/'seat.blend'},dict(seat=targets),BASE15/'画面'/'木椅修订',threads=10,timeout=1050)

