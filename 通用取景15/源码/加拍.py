from 调度 import BASE15,execute
import math
def high(az,el,h,d,lens,stop):
    a,e=map(math.radians,[az,el])
    return [[d*math.cos(e)*math.sin(a),-d*math.cos(e)*math.cos(a),h+d*math.sin(e)],[0,0,h],lens,stop]
plan=dict(arch={'midNear':[[.76,-2.48,1.058],[.636,-.35,.771],55,4.25],'midArch':high(31,23.5,1.19,5.08,53,4.4)},
          seat={'midJoin':[[.147,-.756,2.274],[.54,.444,2.01],56,6.3],'midSeat':high(31,23.5,1.136,4.92,54,5)})
execute('bridge','补位.py',{x+'.blend':BASE15/'原创模型'/'源文件'/(x+'.blend') for x in plan},plan,BASE15/'画面'/'过渡',threads=8)

