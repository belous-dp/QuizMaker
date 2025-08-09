# copies all metadata (ID3) from new downloaded songs to new cutted songs;
# if a length of a cutted song is less than 30s, extends the clip duration up to 30s;
# renames all songs to consistent format using ID3 metadata;
# moves all songs to the main tracks pool and cutted pool

import os
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3
from pydub import AudioSegment

downloaded_dir = os.path.join('.', 'downloads_pool', 'downloaded')
dcutted_dir = os.path.join('.', 'downloads_pool', 'cutted')
tracks_dir = os.path.join('.', 'tracks_pool')
cutted_dir = os.path.join('.', 'cutted_pool')
cutted_length_ms = 30000


def escape_in_filename(str):
    return str.replace('?', '%3F').replace('/', '%2F').replace(':', '%3A')

def song_to_filename(title, artists):
    feat = ''
    if len(artists) > 1 and '(feat. ' not in title:
        feat = ' (feat. ' + ', '.join(artists[1:]) + ')'
    return escape_in_filename(title + feat + ' -- ' + artists[0] + '.mp3')


def rename(song, new_dir=None):
    """
    Renames a song to the format given by song_to_filename(...)

    Args:
        song: path-like -- path to the song
        new_dir: path-like -- path to the directory where save the song to
    """
    song = os.path.normpath(song)
    if new_dir == None:
        new_dir = os.path.dirname(song)
    os.makedirs(new_dir, exist_ok=True)

    mp3 = MP3(song, ID3=EasyID3)
    try:
        artists = mp3['artist'][0].split(', ')
        assert artists and len(artists) > 0
        title = mp3['title'][0]
        assert title
        new_filename = os.path.join(new_dir, song_to_filename(title, artists))
        os.rename(song, new_filename)
        return new_filename
    except Exception as e:
        print("Exception occurred while renaming/moving song", song, ": ",  e)
        return None


def main():
    for song in os.listdir(downloaded_dir):
        if song.endswith('.mp3'):
            song_path = os.path.join(downloaded_dir, song)
            cutted_path = os.path.join(dcutted_dir, song)
            if not os.path.exists(cutted_path):
                print('Cutted song ', cutted_path, "doesn't exists. The song wouldn't be processed.")
                continue

            try:
                cutted_mp3 = AudioSegment.from_file(cutted_path)
                if len(cutted_mp3) < cutted_length_ms:
                    cutted_ceiled = cutted_mp3 + \
                                    AudioSegment.silent(duration=cutted_length_ms-len(cutted_mp3),
                                                        frame_rate=cutted_mp3.frame_rate)
                    cutted_ceiled.export(cutted_path, bitrate='320k')
            except Exception as e:
                print("Exception occurred while trimming song", song,  e)
                continue

            try:
                mp3 = MP3(song_path, ID3=EasyID3)
                artist = mp3['artist']
                title = mp3['title']
                if not artist or not title:
                    print("Incomplete metadata in song", song, ". The song wouldn't be processed")
                    continue
                cutted_mp3 = MP3(cutted_path, ID3=EasyID3)
                cutted_mp3['artist'] = artist
                cutted_mp3['title'] = title
                cutted_mp3.save()
            except Exception as e:
                print("Exception occurred while copying song", song, "'s metadata: ",  e)
                continue

            rename(song_path, new_dir=tracks_dir)
            rename(cutted_path, new_dir=cutted_dir)


if __name__ == '__main__':
    main()

