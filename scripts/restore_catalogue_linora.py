"""Restore the existing Linora catalogue records after matching pages 28-29."""
from catalogue_exact_copy import OUT, Product, Collection, transaction, translated, normal, timezone, json

ar='الخشب: خشب الزان الروماني بتشطيب بني كستنائي وحواف خشبية أنيقة.\nالجلد: سكاى ممتاز في الأجزاء المكسوّة.\nالمعدن: استانلس في الأجزاء والتفاصيل المعدنية.\nالتبطين السفلي: جوخ أسود لحماية سطح المكتب من الخدوش.'
en='Wood: Romanian beech with a chestnut brown finish and elegant wooden edges.\nLeather: premium Sky leather on upholstered areas.\nMetal: stainless steel in metal parts and details.\nUnderside lining: black felt to protect the desk from scratches.'
changes=[]
with transaction.atomic():
 c=Collection.all_objects.rewrite(False).select_for_update().get(slug='linora')
 products=list(Product.all_objects.rewrite(False).select_for_update().filter(collection=c))
 assert len(products)==11
 p=next(p for p in products if p.is_full_set)
 assert p.piece_count==10 and p.component_piece_total==10
 assert p.card_image and p.images.filter(is_visible=True).exists()
 for obj in [c,*products]:
  values={'is_active':True,'is_archived':False}
  if isinstance(obj,Collection):
   values.update(translated('story',ar,en))
   values.update(translated('descriptor','',''))
  else:
   for field in ('care','subtitle','materials','short_description','description'):
    values.update(translated(field,'',''))
   if obj.is_full_set:
    for field in ('materials','short_description','description'):values.update(translated(field,ar,en))
    values.update(price_egp='14000.00',show_price=True)
    values.update(translated('subtitle','10 قطع','10 pieces'))
  for field in ('seo_title','seo_description'):values.update(translated(field,'',''))
  before=normal({k:obj.__dict__[k] for k in values})
  changes.append({'model':type(obj).__name__,'id':obj.pk,'slug':obj.slug,'pages':[28,29],'before':before,'after':values})
 (OUT/'linora-before.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
 for change in changes:
  model=Collection if change['model']=='Collection' else Product
  model.all_objects.rewrite(False).filter(pk=change['id']).update(**change['after'],updated_at=timezone.now())
 for change in changes:
  model=Collection if change['model']=='Collection' else Product
  obj=model.all_objects.rewrite(False).get(pk=change['id'])
  for k,v in change['after'].items():assert normal(obj.__dict__[k])==v
(OUT/'linora-applied.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),'utf8')
print('Restored and verified Linora set, 10 existing pieces and collection; price 14000 EGP.')
