#! /bin/bash
cp -f de.po de.update

find -L ../.. -iname "*.py" | xargs xgettext --from-code=UTF-8 --default-domain=.geminilocale

for i in de.po el.po hu.po ir.po nl.po pl.po sk.po it.po
do
   msgmerge -N $i .geminilocale.po > new_${i}
   mv -f new_${i} $i
   echo $i
done

rm .geminilocale.po
