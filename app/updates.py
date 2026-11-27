"""User-initiated browser update check; no background downloads or installation."""
import webbrowser

def update_url(version):
    return 'https://github.com/radfordwill/relief-studio/releases'

def open_update_page(version):
    return webbrowser.open(update_url(version))
