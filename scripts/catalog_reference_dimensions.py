"""Centimetres transcribed from the supplied dimension photographs, keyed by folder/type.

Tuple order: length, width/depth, height. None means not specified in this reference.
The original annotated photographs are also imported, retaining every dimension callout.
"""
DIMS = {
 1: {'desk-pad':(60,40,None),'name-holder':(32.5,10,11.5),'file-holder':(18,11.5,8.5),'phone-holder':(12.5,9,13),'two-tier-tray':(33,25,10),'tissue-box':(28.5,16,9),'coaster-set':(13,13,5.5),'pen-cup':(8,9,11),'memo-holder':(13,13,5.5),'letter-opener':(18,None,None),'card-box':(12,9,6)},
 2: {'desk-pad':(59,41,None),'memo-holder':(16,15.5,5.5),'pen-cup':(9,9,12),'coaster-set':(14,12,5.5),'two-tier-tray':(32,26,13),'phone-holder':(11,10,14.5),'letter-holder':(21,10,11),'card-box':(13.5,9.5,7.5),'tissue-box':(29,16,8.5),'calendar-holder':(24,27,7),'letter-opener':(18,2.5,None),'name-holder':(45,13.5,15)},
 3: {'desk-pad':(59,41,None),'name-holder':(45,13.5,14),'two-tier-tray':(26,31,12.5),'calendar-holder':(28,21.5,3.5),'pen-cup':(9,9,12.2),'tissue-box':(29.5,16,8),'phone-holder':(11,10,13.5),'letter-holder':(21.6,10.5,11),'memo-holder':(16,14.5,5.5),'coaster-set':(14,12.5,5.5),'card-box':(13.5,10,7.8),'letter-opener':(18.5,2.5,None)},
 4: {'desk-pad':(60,40,None),'name-holder':(38,None,15),'two-tier-tray':(30,26,10),'calendar-holder':(27,None,6),'pen-cup':(9,None,12),'tissue-box':(27,None,9),'phone-holder':(10,None,14),'letter-holder':(20,10,7),'memo-holder':(14,None,7),'coaster-set':(13,None,6),'card-box':(12,None,7)},
 7: {'desk-pad':(60,40,None),'name-holder':(38,None,15),'two-tier-tray':(30,26,10),'calendar-holder':(27,None,6),'pen-cup':(9,None,12),'tissue-box':(27,None,9),'phone-holder':(10,None,14),'letter-holder':(20,None,7),'memo-holder':(14,None,7),'coaster-set':(13,None,6),'card-box':(12,None,7),'letter-opener':(13,None,None)},
 10: {'calendar-holder':(25,20.5,6),'card-box':(10.5,7,4),'coaster-set':(10.5,10.5,5),'letter-holder':(20,10,None),'phone-holder':(8.5,8,8.5),'name-holder':(40,None,7),'two-tier-tray':(30,22.5,10),'pen-cup':(9,6,10),'desk-pad':(59,40,None),'memo-holder':(12,12,5),'tissue-box':(28.5,16.5,7),'letter-opener':(12.5,3.5,None)},
}
DIMS[5] = dict(DIMS[4])
DIMS[6] = dict(DIMS[4])
DIMS[11] = dict(DIMS[2])
DIMS[21] = dict(DIMS[3])
for group, dimensions in {
    8:(25,20.5,6),9:(25,20.5,6),12:(27.5,19.5,12.5),
    13:(40,10,15),14:(28.5,16.5,7),15:(40,None,7),16:(40,10,15),
    17:(35,10,14),18:(35,10,14),38:(28.5,16.5,7),39:(40,None,7),
    40:(28.5,16.5,7),41:(40,None,7),42:(28.5,16.5,7),43:(40,None,7),
}.items():
    DIMS[group]={'product':dimensions}
for group in (19,20):
    DIMS[group]={**DIMS[10], 'card-box':(10.5,7,5.5),'coaster-set':(10,10,5),
                 'phone-holder':(8,8.5,8.5)}
    DIMS[group].pop('letter-opener')  # No measurement annotated on this photo.
DIMS[22]={'memo-holder':(17.5,15,6),'desk-pad':(59,42.5,None),
          'tissue-box':(27.5,17,8),'two-tier-tray':(30,26,10.5),
          'card-box':(13.5,8,5.5),'coaster-set':(16.5,13.5,6),
          'letter-holder':(23,9.5,7.5),'phone-holder':(11,10,12.5),
          'pen-stand':(24,11,None),'pen-cup':(11,11,12)}
# Pen stand: base height 3 cm; separate pen callout 8 cm, no total height stated.
for group in (23,24,25,26,27,47):
    DIMS[group]=dict(DIMS[22])
DIMS[44]={**DIMS[10], 'phone-holder':(8,8.5,8.5)}
DIMS[44].pop('letter-opener')
DIMS[45]=dict(DIMS[44])
DIMS[46]={'name-holder':(40,None,11),'coaster-set':(11,6.5,10),
          'letter-holder':(23,12.5,7.5),'letter-opener':(12.5,3.5,None),
          'phone-holder':(12,9,12),'pen-stand':(23,12,None),
          'pen-cup':(9.5,8.5,11),'desk-pad':(55,39,None),
          'memo-holder':(13,13,4),'tissue-box':(26,14,7),
          'two-tier-tray':(31,27,9.5),'calendar-holder':(27.5,20,3.5)}
