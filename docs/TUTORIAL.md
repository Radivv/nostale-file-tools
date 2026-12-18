# Your own item, from nothing to the server

A walk through one whole job: a new sword with its own name, icon, price and stats, dropped by a monster,
sold by an NPC, checked and packed. Every step is one or two clicks. Nothing is written to the game files
until you press **Save**, and the first save keeps the original as a `.bak` file.

Close the game before you save. Work on a copy of your client if you can.

## 1. Point the tool at your client

Start the program. If it does not find the game by itself, press **Browse…** on the Home page and choose the
`NostaleData` folder. Then open **Database** and press **Build**.

## 2. Make the item from a copy

1. Database → **Items**, type the name of a sword that is close to what you want.
2. Select it and press **New from this…**.
3. Give it a free number and a name. The copy gets its own name and description in every language file of
   your client.

The form for the new item opens right away.

## 3. Set the numbers

Change what you need: price, level, damage, hit rate, class mask, whether it can be traded. Press **Apply**.

## 4. Give it its own icon

1. In the item form, note the **Icon number**. The copy shares its icon with the item it was made from, so
   to give only the new item a new look, type the number of an icon you do not use elsewhere.
2. Gallery → `NSipData.NOS`, type the icon number in the filter, select the icon and press **Replace…**.
3. Choose your PNG. A picture of another size is resized for you; transparency is kept.

## 5. Let a monster drop it

Database → **Monsters**, select the monster, **Edit…**. In the drop list add a line:

```
13890  2.5  1
```

That is: item number, chance in percent, amount. Press **Apply**.

## 6. Check your work

Database → **Tools ▾ → Check for problems…**. A drop of an item that does not exist, a missing name or a
missing icon shows up here. Double-click a row to open the record.

## 7. Save

Press **Save** in the bar at the bottom. The changed archives are written, the originals stay as `.bak`.

## 8. Tell the server

The client now knows the item; the server must know it too.

- Home → **Export for server…** writes the decoded data files the open-source server parsers read
  (`Item.dat`, `monster.dat`, the language files, the map grids). Import them the way your server expects.
- To sell the item at an NPC: Maps → **More ▾ → Server world**, select the NPC (or put a new one on the map),
  add the item number to its shop list, press **Apply**, then **Export SQL…**. Check the table and column
  names against your database before you run the file - they follow the NosCore server.

## 9. Give the change to your players

Home → **Create mod pack…** makes one small `.ntmod` file with only what you changed. On another client:
Home → **Apply mod pack…**. Share packs only where that is allowed.

## If something went wrong

- Database → **Tools ▾ → History of changes…** lists every saved change; select rows and take them back.
- Or close the program and rename the `.bak` file back to `.NOS`.

## The same job from the command line

```bash
python -m nostale_tools check "C:/Nostale/NostaleData"          # exit code 1 when errors are found
python -m nostale_tools server-export "C:/Nostale/NostaleData" out/server uk
python -m nostale_tools modpack-create "C:/Nostale" my-mod.ntmod "My mod"
```
