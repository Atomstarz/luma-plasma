# Публикация из архива

В архиве есть исходники, GPL-3.0-or-later, снимок приложения, тесты и процесс GitHub Actions для Debian 13.
Архив не содержит учётных данных, пользовательских настроек или каталога .git.

Если репозитория ещё нет, открой терминал в распакованном каталоге. Убедись, что выбран нужный аккаунт в GitHub CLI. Последняя команда создаст **публичный** репозиторий и отправит туда код. Если Luma уже опубликована, используй обычный git clone.

```sh
sudo apt install git gh
gh auth login
gh auth status
git init -b main
git add .
git status --short
git commit -m "Initial release of Luma for Plasma"
gh repo create luma-plasma --public --source=. --remote=origin --push
```

Git использует локально настроенные имя и адрес автора. Для сборки пакета используй ./build.sh. Создать черновик первого выпуска с собранным файлом можно из каталога проекта.

```sh
gh release create v0.1.0 dist/luma-plasma_0.1.0_all.deb --draft --prerelease --title "Luma 0.1.0" --notes "Experimental build for Debian 13 and Plasma 6.3. See README for the live test checklist."
```
