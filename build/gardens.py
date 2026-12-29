"""Local planting plans for the four Moon Gardens. Only verified base-game CS2 assets."""
TREES={
 'Cypress01','Bamboo01','BirchTree01','CherryBlossom01','AppleTree01',
 'StonePine01','PineTree01','SpruceTree01','SycamoreMaple01',
 'OakTree01','NA_LondonPlaneTree01','EU_ChestnutTree01'
}
def dress(obj,x,z):
 theme={(-102,-66):'gold',(102,-66):'jade',(-102,-140):'plum',(102,-140):'pine'}[x,z]
 def put(name,u,v,angle=0):
  obj(name,(x+u,.43,z+v),angle)
 def tree(tag,u,v):
  put(tag,u,v,int((u*23+v*31+x)%360))
 def stone(u,v,i=1):
  put('Boulder%02d'%i,u,v,(i*73)%360)
  for j in range(3):
   put(('Rock01','Rock04','Rock10')[j],u+(2.9 if u<0 else -2.9),v+1.1*(j-1),j*45)
 def seat(u,v,shade=True):
  for dv in [-1.55,1.55]:put('DeckChair01',u,v+dv,-90 if u>0 else 90)
  if shade:put('Parasol01',u+(2 if u>0 else -2),v)
 def cafe(u,v):
  put('TableCommercial01',u,v,0)
  put('ChairCommercial01',u-1.2,v,90)
  put('ChairCommercial01',u+1.2,v,-90)
  put('Parasol01',u,v-1.35,0)
 def hedge(u,v,dx,dz,n,flowers):
  for j in range(n):
   put(flowers[j%len(flowers)],u+j*dx,v+j*dz,j*43)
 mix=('FlowerBushCity02','GreenBushCity01','FlowerBushCity03','FlowerBushCity01')
 # Symmetric outer perimeter canopy framing, distinct species palette between West (X>0) and East (X<0).
 edges={
  'gold':('BirchTree01','Cypress01','AppleTree01','CherryBlossom01','Cypress01'),
  'jade':('CherryBlossom01','NA_LondonPlaneTree01','OakTree01','BirchTree01','AppleTree01'),
  'plum':('Bamboo01','Cypress01','Bamboo01','CherryBlossom01','Bamboo01'),
  'pine':('SpruceTree01','EU_ChestnutTree01','PineTree01','OakTree01','BirchTree01')
 }[theme]
 lamp='LightpolePark01' if x<0 else 'LightpolePark02'
 bench='GardenBench03' if x<0 else 'GardenBench02'
 trash='Trashbin01' if x<0 else 'Trashbin02'
 for sx in (-1,1):
  for sz in (-1,1):
   for i,(u,v) in enumerate([(30,20),(31,11),(31,3.6),(20,20),(10,20)]):
    tree(edges[i],sx*u,sz*v)
   # Inner corner park lamps & floral accents for lush night/day density
   put(lamp,sx*14.5,sz*14.5,0)
   if theme=='plum':
    tree('Bamboo01',sx*25,sz*16)
    tree('Bamboo01',sx*27,sz*8)
   elif theme=='gold':
    tree('Bamboo01',sx*25,sz*16)
    hedge(sx*4.5,sz*4.5,sx*2.6,0,2,('Flowerbed02','Flowerbed01'))
   elif theme=='jade':
    tree('BirchTree01',sx*25,sz*16)
    hedge(sx*3,sz*5.2,sx*1.95,0,3,mix)
   else:
    tree('PineTree01',sx*25,sz*16)
    put('GreenBushCity01',sx*6.5,sz*3.5)
    put('FlowerBushCity01',sx*4.5,sz*6.0)
  put(trash,sx*13.8,4.2)
  hedge(sx*5,16,0,2.35,4,mix)
  hedge(sx*5,-16,0,-2.35,4,mix[::-1])
 if theme=='gold':
  # East-front: Golden Ginkgo classical twin-fountain & Taihu rockery court.
  for sx in (-1,1):
   put('LargeFountain01',sx*21,0)
   put('SmallFountain01',sx*21,sx*15.5)
   stone(sx*23,sx*11,1 if sx>0 else 3)
   seat(sx*16,-sx*10,False)
   put(bench,sx*15,0,sx*90)
   hedge(sx*27.5,-7,0,2.25,7,mix)
 elif theme=='jade':
  # West-front: Yulan Magnolia modern mirror-water & sunny cafe terrace court.
  put('LargeFountain02',-21,0)
  put('SmallFountain02',21,0)
  for k in (-1,1):
   stone(-21,10*k,2 if k>0 else 5)
   hedge(-15,8*k,0,2*k,4,mix)
   seat(19,7*k)
   cafe(24,13*k)
   put(bench,15,12*k,90)
   hedge(26,3*k,0,2.2*k,6,mix)
  hedge(16,0,2.7,0,5,('Flowerbed01','Flowerbed02'))
 elif theme=='plum':
  # East-rear: Red Plum classical bamboo-screen & mountain-stone court.
  put('LargeFountain01',20,0)
  put('SmallFountain01',-20,-14)
  for u,v,i in [(-22,-7,1),(-17,-11,4),(-17,10,2),(-25,11,3),(18,11,7)]:
   stone(u,v,i)
  seat(-17,0)
  hedge(-24,-2,0,2,5,('GreenBushCity01','FlowerBushCity02'))
  put(bench,15,-7,90)
  put(bench,15,7,90)
 else:
  # West-rear: Stone Pine twin-fountain & shaded leisure grove.
  tree('StonePine01',0,0)
  put('LargeFountain01',-21.25,-4)
  put('LargeFountain02',21,7)
  for u,v,i in [(-23,8,5),(-18,12,4),(17,-11,3),(23,-11,7)]:stone(u,v,i)
  seat(17,-2,False)
  cafe(-18,-13)
  put(bench,-15,-4,-90)
  put('GardenBench04',15,8,90)
  for k in (-1,1):hedge(27.5*k,-6,0,2.25,6,mix)
