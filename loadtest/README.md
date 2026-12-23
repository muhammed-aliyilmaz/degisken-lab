# Yük testi: gerçekçi bir sınıf

`loadtest.py`, uygulamayı gerçek bir sınıf gibi kullanır ve öğrencilerin telefonda **gerçekte ne gördüğünü** ölçer.

- Her öğrenci ayrı bir Chromium sekmesidir, telefon ekranıyla açılır (Pixel 7, Galaxy S9+, iPhone 13, iPhone SE).
- Öğrenciler `--join-window` süresine yayılarak tek tek gelir, QR bağlantısını (`?pin=...`) açar, takma adını harf harf yazar. Yarısı avatar seçer, sonra "Join"e basar.
- Her soruda öğrenci, insan benzeri bir düşünme süresi bekledikten sonra rastgele bir cevaba dokunur. Bazı öğrenciler doğal olarak daha hızlıdır.
- Dokunuştan sonra 1,5 saniye içinde bir şey olmazsa, gerçek bir öğrenci gibi **tekrar dokunur**. Bu tekrarlar sayılır.
- Soruların yaklaşık %10'unda öğrenci hiç cevap vermez (`--no-answer`).
- Öğretmen sekmesi (dizüstü ekranı) herkes gelince lobide `--lobby-idle` saniye bekler, sonra "Başlat"a basar. Her skor tablosundan `--teacher-delay` saniye sonra "Devam"a basar.

## Ölçülenler

| Ölçüm | Ne demek | Hedef (p95) |
|---|---|---|
| Join (tap -> lobby) | "Join"e basınca lobiye geçiş | ≤ 3 sn |
| Start reaches phone | Öğretmen "Başlat"a basınca oyunun telefona ulaşması | ≤ 3 sn |
| Question shown late | Soru açıldığında butonların telefonda ne kadar geç göründüğü (kaybedilen cevap süresi) | ≤ 1,5 sn |
| Tap -> answer confirmed | Cevaba dokunmaktan "Cevap alındı" ekranına | ≤ 1,5 sn |
| Longest countdown pause | Telefondaki sayacın değişmeden kaldığı en uzun süre ("süre donması") | ≤ 2 sn |
| answers LOST | Öğrenci dokunmuş ama sonuçta "cevap yok" görünmüş | 0 |
| Server CPU | Streamlit sürecinin CPU'su; %100 = tam bir çekirdek (aynı makinedeyse) | |

Testin sonunda `VERDICT: PASS` ya da `FAIL (...)` yazar. Ayrıntılar `loadtest-result.json` dosyasına kaydedilir.

## Kurulum

```bash
pip install -r loadtest/requirements.txt
```

```bash
playwright install chromium
```

## Çalıştırma

Uygulamayı kendi bilgisayarınızda sunucu olarak başlatın:

```bash
cd app && streamlit run streamlit_app.py --server.address 0.0.0.0
```

Testi başka bir terminalde çalıştırın:

```bash
python loadtest/loadtest.py --url http://localhost:8501 --students 30
```

Faydalı seçenekler:

- `--students 40`: öğrenci sayısı.
- `--questions 14`: oyunun tamamı (varsayılan 4 soru).
- `--topic w5`: oynanacak konu (`mixed`, `w1` … `w7` ya da `vars`; varsayılan `mixed`).
- `--headed`: tarayıcıları ekranda gösterir.
- `--join-window 60`: öğrencilerin kaç saniyeye yayılarak katılacağı.

Yayındaki bir adresi de test edebilirsiniz. O durumda sunucu CPU'su ölçülmez, gecikmeler ölçülür. Streamlit Community Cloud'da uygulama bir çerçeve (iframe) içinde açılır; doğrudan uygulamanın kendisini açmak için adresin sonuna `/~/+/` ekleyin:

```bash
python loadtest/loadtest.py --url https://UYGULAMANIZ.streamlit.app/~/+ --students 30
```

## Sonucu doğru okumak için

- **30 tarayıcı da ciddi işlemci ister.** Test sunucuyla aynı bilgisayarda çalışırsa tarayıcılar sunucuyla yarışır ve sonuç, gerçek sınıftakinden kötü çıkar. Makine %85'in üzerinde meşgulse test bir uyarı yazar.
- En gerçekçi kurulum şu: sunucu sizin bilgisayarınızda, test **ikinci bir bilgisayarda**, ikisi aynı Wi-Fi'da. Testteki `--url` olarak sunucunun yerel IP adresini verin (örneğin `http://192.168.1.20:8501`); bu adres öğretmen ekranındaki QR kodun altında yazar.
- Böylece Wi-Fi da teste dahil olur. 30 telefonun gerçekte aynı erişim noktasını paylaşacağını unutmayın.
- Test öğretmenin ve öğrencilerin tıklamalarını Python'dan yapar, ama ekranda görüneni gerçek tarayıcı içinden ölçer. Yani "sayaç dondu" ya da "tıklama işlenmedi" sonuçları öğrencinin göreceği şeyin kendisidir.
