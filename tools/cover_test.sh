#!/bin/bash
# Which free image hosts accept brand/cover.jpg from Actions
f=brand/cover.jpg; ls -la $f
echo "== catbox"; curl -sS -m 60 -F reqtype=fileupload -F "fileToUpload=@$f" https://catbox.moe/user/api.php; echo " rc=$?"
echo "== litterbox"; curl -sS -m 60 -F reqtype=fileupload -F time=72h -F "fileToUpload=@$f" https://litterbox.catbox.moe/resources/internals/api.php; echo " rc=$?"
echo "== 0x0"; curl -sS -m 60 -A "momo-bot/1.0" -F "file=@$f" https://0x0.st; echo " rc=$?"
echo "== tmpfiles"; curl -sS -m 60 -F "file=@$f" https://tmpfiles.org/api/v1/upload; echo " rc=$?"
echo "== uguu"; curl -sS -m 60 -F "files[]=@$f" https://uguu.se/upload; echo " rc=$?"
echo "== freeimage"; curl -sS -m 60 -F "source=@$f" -F key=6d207e02198a847aa98d0a2a901485a5 -F format=txt https://freeimage.host/api/1/upload; echo " rc=$?"
