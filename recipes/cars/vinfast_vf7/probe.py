from flatmap import *
P=lambda ox,oy,s,q:[(ox+x/s,oy+y/s) for x,y in q]
if __name__=="__main__": print('chin bottom side g7 x=.93',onplane('g7',P(230,1000,1,[(64,975),(90,1010),(140,1035),(200,1048)]),0,.93).round(3).tolist())
if __name__=="__main__": print('chin top g7',onplane('g7',P(230,1000,1,[(66,953),(90,970),(130,980),(180,982)]),0,.93).round(3).tolist())
if __name__=="__main__": print('lip top far z=-2.2',onplane('far',P(900,850,.6,[(780,1075),(1000,1075),(1200,1062),(1300,1040)]),2,-2.2).round(3).tolist())
if __name__=="__main__": print('lip bot far z=-2.23',onplane('far',P(900,850,.6,[(780,1110),(1000,1107),(1200,1100),(1310,1082)]),2,-2.23).round(3).tolist())
if __name__=="__main__": print('radar far',onplane('far',P(900,850,.6,[(690,963),(850,963),(830,1070),(705,1070)]),2,-2.21).round(3).tolist())
if __name__=="__main__": print('grille top far',onplane('far',P(900,850,.6,[(780,948),(1220,948)]),2,-2.19).round(3).tolist())
if __name__=="__main__": print('arch inner F g7',onplane('g7',A(TR['archFi']['tr']['g7'])[::8],0,.94).round(3).tolist())
if __name__=="__main__": print('arch inner R g7',onplane('g7',A(TR['archRi']['tr']['g7'])[::8],0,.94).round(3).tolist())
if __name__=="__main__": print('sill bottom',onplane('g7',A(TR['sillB']['tr']['g7'])[::40],0,.87).round(3).tolist())
if __name__=="__main__": print('sill top',onplane('g7',A(TR['sillT']['tr']['g7'])[::40],0,.875).round(3).tolist())
if __name__=="__main__": print('rear bumper side g7: bottom',onplane('g7',P(2500,980,1,[(905,1075),(935,1077),(980,1030),(1030,980),(1075,930),(1095,870)]),0,.80).round(3).tolist())
if __name__=="__main__": print('rear bumper center silhouettes at x=0',onplane('g7',P(2500,980,1,[(1057,480),(1060,600),(1060,750),(1085,780),(1100,830),(1095,870),(1075,930),(1030,980)]),0,.3).round(3).tolist())
if __name__=="__main__": print('window F',onplane('g7',A(TR['winF']['tr']['g7'])[::10],0,.72).round(3).tolist())
if __name__=="__main__": print('mudflap/arch rear front edge',onplane('g7',P(2500,980,1,[(245,940),(230,1020),(215,1130)]),0,.93).round(3).tolist())
if __name__=="__main__": print('wheel top',onplane('g7',P(230,1000,1,[(520,652),(745,960)]),0,.9).round(3).tolist())
if __name__=="__main__":
  for v in("far","g4"): print(v,'mirror', onplane(v,P(900,850,.6,[(1483,295),(1330,250),(1395,241),(1390,345)]) if v=='far' else P(2050,850,1.3,[(665,430),(520,305),(485,400)]),2,-.55).round(3).tolist())
