"""Tree placements in game space. Source IDs remain independent of the build path."""
import uuid
def asset_id(key):
 return uuid.uuid5(uuid.NAMESPACE_URL,'https://github.com/lqq061993-create/city-skylines/assets/red-plum/'+key).hex
species=['GinkgoGold','YulanBloom','RedPlumBloom']
scales={'GinkgoGold':1.4,'YulanBloom':1.9,'RedPlumBloom':2.6}
def placements():
 yield 'GinkgoGold',-102,.41,-66,-34
 yield 'YulanBloom',102,.41,-66,52
 yield 'RedPlumBloom',-102,.41,-140,124
