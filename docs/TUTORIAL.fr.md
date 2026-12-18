# Votre propre objet : de zéro jusqu'au serveur

Un travail complet, pas à pas : une nouvelle épée avec son nom, son icône, son prix et ses statistiques,
lâchée par un monstre, vendue par un PNJ, vérifiée et empaquetée. Chaque étape tient en un ou deux clics.
Rien n'est écrit dans les fichiers du jeu avant d'appuyer sur **Enregistrer**, et le premier enregistrement
garde l'original en fichier `.bak`.

Fermez le jeu avant d'enregistrer. Si possible, faites d'abord une sauvegarde
(Outils → *Sauvegardes du client…*).

## 1. Indiquer le client au programme

Lancez le programme. S'il ne trouve pas le jeu, appuyez sur **Choisir…** sur la page Accueil et choisissez
le dossier `NostaleData`. Ouvrez ensuite **Base de données** et appuyez sur **Créer**.

## 2. Créer l'objet à partir d'une copie

1. Base de données → **Objets**, tapez le nom d'une épée proche de ce que vous voulez.
2. Sélectionnez-la et appuyez sur **Nouveau à partir de…**.
3. Donnez un numéro libre et un nom. La copie reçoit son propre nom et sa description dans chaque fichier
   de langue.

Le formulaire du nouvel objet s'ouvre aussitôt.

## 3. Régler les nombres

Changez ce qu'il faut : prix, niveau, dégâts, précision, masque de classe, échange. Appuyez sur
**Appliquer**. Le bouton **Effets…** ouvre les effets supplémentaires de l'objet.

## 4. Lui donner sa propre icône

1. Galerie → `NSipData.NOS` → **Ajouter une nouvelle icône…** et choisissez votre PNG. Le programme indique
   son numéro.
2. Dans le formulaire de l'objet, tapez ce numéro dans **Numéro d'icône**.

## 5. Le faire lâcher par un monstre

Base de données → **Monstres**, sélectionnez le monstre, **Modifier…**. Ajoutez une ligne à la liste des
butins :

```
13890  2.5  1
```

C'est-à-dire : numéro d'objet, chance en pour cent, quantité. Appuyez sur **Appliquer**.

## 6. Vérifier le travail

Base de données → **Outils ▾ → Chercher les erreurs…**. Un butin d'objet inexistant, un nom ou une icône
manquants apparaissent ici. Un double-clic ouvre l'enregistrement.

## 7. Enregistrer

Appuyez sur **Enregistrer** dans la barre du bas. Les archives modifiées sont écrites, les originaux restent
en `.bak`.

## 8. Prévenir le serveur

Le client connaît maintenant l'objet ; le serveur doit le connaître aussi.

- Accueil → **Export pour serveur…** écrit les fichiers de données décodés que lisent les analyseurs des
  serveurs open source (`Item.dat`, `monster.dat`, fichiers de langue, grilles de cartes). Importez-les comme
  votre serveur l'attend.
- Pour le vendre chez un PNJ : Cartes → **Plus ▾ → Monde du serveur**, sélectionnez le PNJ (ou placez-en un),
  ajoutez le numéro d'objet à sa boutique, **Appliquer**, puis **Exporter en SQL…**. Vérifiez les noms de
  tables et de colonnes avec votre base avant d'exécuter le fichier - ils suivent le serveur NosCore.

## 9. Donner le changement aux joueurs

Accueil → **Créer un pack de mods…** produit un petit fichier `.ntmod` avec seulement ce que vous avez
changé. Sur un autre client : Accueil → **Appliquer un pack de mods…**. Ne partagez les packs que là où
c'est permis.

## Si quelque chose a mal tourné

- Base de données → **Outils ▾ → Historique des changements…** liste chaque changement enregistré ;
  choisissez des lignes et annulez-les.
- **Outils ▾ → Sauvegardes du client…** remet tous les fichiers d'un coup.
- Ou fermez le programme et renommez le fichier `.bak` en `.NOS`.
