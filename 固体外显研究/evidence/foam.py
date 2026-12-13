import math
for x in (0,.5,1,.25,.75):
  errors=[abs((8+2*math.sin(2*math.pi*x)**2)*u-8*u) for u in [i/20 for i in range(21)]]
  print(x,'peak deviation mm',max(errors),'passes 0.5 mm',max(errors)<=.5)
  assert (max(errors)<=.5)==(x in (0,.5,1))
