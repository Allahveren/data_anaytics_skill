# Metrik tərifləri
| Metrik | Biznes tərifi | Formula | Mənbə | Filtrlər | Səviyyə | Məsul | Razılaşdırılıb |
|---|---|---|---|---|---|---|---|
| Gəlir | Satılmış malların ƏDV daxil dəyəri | sum(revenue) | POS: revenue | Geri qaytarmalar (mənfi sətirlər) çıxarılıb | gün × mağaza × kateqoriya | Maliyyə | B |
| Satış həcmi | Satılmış ədəd | sum(units) | POS: units | — | gün × mağaza × kateqoriya | Kommersiya | B |
| Stok çatışmazlığı payı | Stokun bitdiyi günlərin payı | mean(stockout) | Anbar: stockout | — | gün × mağaza × kateqoriya | Təchizat | B |
