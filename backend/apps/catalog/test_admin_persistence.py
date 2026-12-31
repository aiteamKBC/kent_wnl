"""Round-trip saved values through real admin POSTs and fresh GETs."""
from decimal import Decimal
from django import forms
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from apps.core.models import Page
from .models import CrystalProduct
from .test_api import CatalogFixture

def values(form):
    data = {}
    for name, field in form.fields.items():
        if isinstance(field, forms.FileField):
            continue
        value = form[name].value()
        if isinstance(field, forms.BooleanField):
            if value: data[form.add_prefix(name)] = 'on'
        else:
            data[form.add_prefix(name)] = '' if value is None else value
    return data

class AdminPersistenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser('persistence-admin',password='test-only-password')
        cls.crystal = CrystalProduct.objects.create(slug='persistence-crystal',name_ar='قطعة اختبار',name_en='Test crystal',color='gold',cover='crystal/test.jpg',price=1500)
    def setUp(self):
        self.client.force_login(self.user)
    def payload(self, response):
        data = values(response.context['adminform'].form)
        for inline in response.context['inline_admin_formsets']:
            data.update(values(inline.formset.management_form))
            for form in inline.formset.forms:
                data.update(values(form))
        data['_save'] = 'Save'
        return data
    def test_crystal_list_save_reopen_and_public_price(self):
        url = reverse('admin:catalog_crystalproduct_changelist')
        response = self.client.get(url)
        formset = response.context['cl'].formset
        data = values(formset.management_form)
        for form in formset.forms:
            data.update(values(form))
            if form.instance.pk == self.crystal.pk:
                data[form.add_prefix('price')] = '2400'
        data['_save'] = 'Save'
        saved = self.client.post(url,data)
        self.assertEqual(saved.status_code,302)
        self.crystal.refresh_from_db()
        self.assertEqual(self.crystal.price,Decimal('2400'))
        reopened = self.client.get(url).context['cl'].formset
        form = next(f for f in reopened.forms if f.instance.pk == self.crystal.pk)
        self.assertEqual(Decimal(form['price'].value()),Decimal('2400'))
        public = self.client.get(reverse('catalog:crystal-list')).json()
        self.assertEqual(next(p for p in public if p['slug']==self.crystal.slug)['price'],2400)
    def test_crystal_details_preserve_price_text_stock_and_hidden_price(self):
        url = reverse('admin:catalog_crystalproduct_change',args=[self.crystal.pk])
        data = self.payload(self.client.get(url))
        expected = {'price':'2400.50','stock_quantity':'7','name_ar':'اسم محفوظ','name_en':'Saved name','description_ar':'وصف محفوظ\nسطر ثانٍ','dimensions_ar':'20 × 30 سم','materials_ar':'كريستال','care_ar':'تنظيف بقطعة قماش','seo_title_ar':'عنوان محفوظ'}
        data.update(expected)
        data.pop('show_price',None)
        response = self.client.post(url,data)
        self.assertEqual(response.status_code,302, str(response.context and response.context['adminform'].form.errors))
        self.crystal.refresh_from_db()
        self.assertEqual(self.crystal.price,Decimal('2400.50'))
        self.assertFalse(self.crystal.show_price)
        form = self.client.get(url).context['adminform'].form
        for name,value in expected.items():
            self.assertEqual(str(form[name].value()),value,name)
        # Saving a second time without editing must retain exactly the same data.
        self.assertEqual(self.client.post(url,self.payload(self.client.get(url))).status_code,302)
        self.crystal.refresh_from_db()
        self.assertEqual(self.crystal.price,Decimal('2400.50'))
        self.assertEqual(self.crystal.description_ar,expected['description_ar'])
    def test_content_page_retains_text_after_save_and_reopen(self):
        page = Page.objects.create(slug='about',title_ar='قبل',title_en='Before')
        url=reverse('admin:core_page_change',args=[page.pk])
        data=self.payload(self.client.get(url))
        data.update(title_ar='عنوان محفوظ',body_ar='<p>نص محفوظ</p>',seo_title_ar='عنوان البحث')
        result=self.client.post(url,data)
        self.assertEqual(result.status_code,302)
        form=self.client.get(url).context['adminform'].form
        for key in ['title_ar','body_ar','seo_title_ar']:
            self.assertEqual(form[key].value(),data[key])


class SetAndPiecePersistenceTests(CatalogFixture):
    payload = AdminPersistenceTests.payload
    def setUp(self):
        user=get_user_model().objects.create_superuser('price-admin',password='test-only-password')
        self.client.force_login(user)
    def test_sets_and_pieces_retain_prices_and_descriptions(self):
        for model, product, price in [('deskset',self.set14,'25000.00'),('piece',self.box,'8000.00')]:
            with self.subTest(model=model):
                url=reverse(f'admin:catalog_{model}_change',args=[product.pk])
                data=self.payload(self.client.get(url))
                data.update(price_egp=price,compare_at_price='30000.00',show_price='on',short_description_ar='وصف محفوظ بعد إعادة الفتح')
                response=self.client.post(url,data)
                self.assertEqual(response.status_code,302,str(response.context and response.context['adminform'].form.errors))
                product.refresh_from_db()
                self.assertEqual(product.price_egp,Decimal(price))
                form=self.client.get(url).context['adminform'].form
                self.assertEqual(Decimal(form['price_egp'].value()),Decimal(price))
                self.assertEqual(form['short_description_ar'].value(),data['short_description_ar'])
                api=self.client.get(reverse('catalog:product-detail',args=[product.slug])).json()
                self.assertEqual(Decimal(str(api['price'])),Decimal(price))
    def test_price_stock_bulk_save_retains_each_row_independently(self):
        url=reverse('admin:catalog_pricestock_changelist')
        formset=self.client.get(url).context['cl'].formset
        data=values(formset.management_form)
        expected={self.set14.pk:Decimal('25000.00'),self.box.pk:Decimal('8000.00')}
        for form in formset.forms:
            data.update(values(form))
            if form.instance.pk in expected:
                data[form.add_prefix('price_egp')]=str(expected[form.instance.pk])
        data['_save']='Save'
        self.assertEqual(self.client.post(url,data).status_code,302)
        for form in self.client.get(url).context['cl'].formset.forms:
            if form.instance.pk in expected:
                self.assertEqual(Decimal(form['price_egp'].value()),expected[form.instance.pk])
