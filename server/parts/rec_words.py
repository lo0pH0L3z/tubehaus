# TubeHaus server, part "rec_words": loaded by tubehaus_server.py into its one namespace, in order
# ---------- a title's own words, for the recommendations (shorts_rec, home_rec) ----------
import unicodedata

# A title's own words cut exactly as the apps cut them: the same keys either way
REC_STOP = {"shorts", "short", "youtubeshorts", "viral", "fyp", "trending", "video", "youtube", "new", "official"}
# Everyday words that say nothing about a video (the years too, as in the apps)
REC_GENERIC = {
    "the", "and", "for", "with", "you", "your", "this", "that", "from", "are", "was", "how", "what", "why", "who", "when",
    "best", "top", "full", "part", "episode", "ep", "vs", "feat", "ft", "live", "music", "mv", "lyrics", "lyric", "audio",
    "hd", "4k", "1080p", "2024", "2025", "2026", "2027", "day", "time", "first", "last", "most", "ever", "all", "can", "will",
    "about", "just", "out", "not", "but", "one", "two", "my", "me", "we", "our", "his", "her", "they", "it", "is", "in", "on",
    "of", "to", "a", "an", "at", "by", "or", "be", "do", "so", "no", "up", "if", "as",
    "공식", "영상", "라이브", "풀버전", "하이라이트", "모음", "최신", "오늘", "이번", "그리고", "진짜", "너무", "정말", "가장",
    "하는", "있는", "없는", "되는", "하기", "보기", "합니다", "입니다", "ㅋㅋ", "ㅋㅋㅋ", "eng", "sub", "kor",
}
REC_PARTICLES = ("에서", "으로", "까지", "부터", "에게", "한테", "의", "를", "을", "이", "가", "은", "는", "에", "와", "과", "도", "로")


def _rec_runs(s):
    """The runs of letters and digits, as Learn.letterRuns: one Kotlin Char is one UTF-16 unit, so a
    character past U+FFFF is neither and ends a run."""
    out, run = [], []
    for c in s:
        if c <= "\uffff" and unicodedata.category(c) in ("Lu", "Ll", "Lt", "Lm", "Lo", "Nd"):
            run.append(c)
        elif run:
            out.append("".join(run))
            run = []
    if run:
        out.append("".join(run))
    return out


def _rec_word(w):
    """A Korean word without its particle: "아이유의", "아이유를" are "아이유"."""
    if not any("\uac00" <= c <= "\ud7a3" for c in w):
        return w
    p = next((p for p in REC_PARTICLES if len(w) > len(p) + 1 and w.endswith(p)), None)
    return w[:-len(p)] if p else w


def _rec_words(title):
    """A title's own words (its #hashtags are tokens already): lower case, particles and everyday words left out.
    As Learn.words in rec/Recommend.kt on the android-app branch."""
    t = re.sub(r"#[^ \t\n\x0b\f\r#]+", " ", str(title or "").lower())     # (\s in Kotlin is ASCII only)
    ws = (_rec_word(w) for w in _rec_runs(t))
    return list(dict.fromkeys(w for w in ws if len(w) >= 2 and w not in REC_GENERIC and w not in REC_STOP
                              and not all(unicodedata.category(c) == "Nd" for c in w)))[:12]


# ---------- which profile keys are topics ----------
# The profile (shorts_rec) learns a score per topic: a video's tags, its #hashtags and, for a regular video, its
# title words. REC_GENERIC above keeps the cut the same as the apps', but it leaves out only everyday words, so
# profiles also filled up with "making", "tried", "insane", "literally", "4k", "#minecraftshorts". Those took the
# real topics' places among the 500 kept and were searched as Home's "a few of your words". rec_topic_junk(key)
# says whether a key says nothing about what a video is about: function words and everyday verbs (every form),
# hype words, YouTube's own words, hashtag spam, years and resolutions, in each language the apps ship. The profile
# drops such keys when it is loaded and before it is written (_sh_load, _rec_trim), so they never score, wherever
# they came from (a viewing, a device's merge, a backup, a profile saved before this). The cut above is unchanged.
def _rt_words(s):
    return frozenset(s.split())


# English: function words, pronouns, contractions as the cut leaves them (don't -> "don"), numbers in words, time
# words, YouTube's own words, hype and filler.
_RT_EN = _rt_words("""
a about above across after again against ago ah ahead all almost along already also although always am among an and
another any anybody anymore anyone anything anyway anyways anywhere are aren around as at away back be because been
before behind being below beside besides between beyond both but by can cannot cant could couldn did didn do does
doesn doing don done down during each either else enough even ever every everybody everyone everything everywhere
except few for from further had hadn has hasn have haven having he her here hers herself him himself his how however
i if im in inside instead into is isn it its itself ive just least less let lets like ll many may maybe me might
mine more most much must my myself near neither never no nobody none nor not nothing now nowhere of off often oh
on once one only onto or other others otherwise our ours ourselves out outside over own per perhaps quite rather
re same shall she should shouldn since so some somebody someone something sometimes somewhere soon such than that
thats the their theirs them themselves then there theres these they thing things this those though through thru thus
till to too toward towards under unless until up upon us very via was wasn we were weren what whatever whats when
whenever where wherever whether which while who whoever whole whom whose why will with within without won would
wouldn ya yall ye yes yet you youd youll your youre yours yourself yourselves ve gonna wanna gotta kinda sorta lemme
gimme dunno ain cuz coz bc tho thru lol lmao omg wtf idk tbh imo btw pls plz yeah yep nope nah wow bro bruh dude guys
guy hey hi hello thanks thank bye
zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen
eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred hundreds thousand thousands million
millions billion billions first second third fourth fifth sixth seventh eighth ninth tenth half double triple once
twice
today tonight yesterday tomorrow now day days daily week weeks weekly month months monthly year years yearly hour
hours minute minutes min mins sec secs seconds moment moments time times morning night evening afternoon
monday tuesday wednesday thursday friday saturday sunday january february march april june july august september
october november december
video videos vid vids clip clips channel channels subscribe subscribed subscriber subscribers sub subs comment
comments shorts short youtube yt youtuber youtubers official full fullhd hd uhd hdr remastered episode episodes ep eps
part parts pt vol volume chapter season seasons series edition version ver update updates teaser preview recap
highlight highlights compilation moments pov edit edits shortsfeed shortvideo shortsvideo ytshorts youtubeshorts
fyp foryou foryoupage viral trending trend explore reels tiktok instagram stream streams streaming stream live
new newest latest old older oldest best better good great greatest bad worse worst top ultimate epic insane insanely
crazy craziest amazing amazingly awesome incredible incredibly unbelievable shocking shocked surprising surprised
impossible hardest harder hard easiest easier easy simple simplest quick quickly fast faster fastest slowly huge
massive tiny bigger biggest smaller smallest little long longer longest perfect perfectly real really
actually literally honestly basically seriously totally completely absolutely definitely probably finally only
still almost already rarely wild wildest rare rarest secret secrets hidden famous popular legendary legend iconic
extreme brutal hilarious unexpected expected weird weirdest strange strangest stupid dumb smart smartest cool nice
true truth fake ever forever must sure free cheap cheapest expensive important serious entire whole every each
different same other another such ways way lot lots stuff kind kinds type types reason reasons fact facts question
questions answer answers problem problems mistake mistakes tip tips trick tricks idea ideas thing things people person
everyone someone nobody anyone life story stories place places list help start end side point vs versus ft feat
featuring prod pres presents exclusive original reupload subtitle subtitles subtitled sub dub dubbed eng cc
worth worthy painful beginner beginners guide honest opinion opinions thoughts proof
asmr vlog
""") - _rt_words("asmr vlog")         # (formats people do follow: kept)

# Everyday English verbs: every form of them. A verb that is also a topic (cook, fish, train, race, draw, dance,
# build, code, game, skate) is left out on purpose; their -ing forms are kept by REC_TOPIC_KEEP besides.
_RT_VERBS = """
accept add admit agree allow appear apply argue arrive ask attempt avoid become begin believe belong blow
borrow break bring buy call care carry catch cause change check cheat choose claim clean close come compare complain
consider continue copy cost count cry cut decide destroy describe die disappear discover do drink drop eat
end enjoy escape expect explain expose fail fall feel fill find finish fit fix follow forget get give go grab grow
guess happen hate have hear help hide hit hold hope hurt ignore imagine include join jump keep kill know laugh lay
lead leave let lie like listen live look lose love make mean meet miss move need notice offer open order own pass pay
pick plan play prank predict prefer prepare pretend prove pull push put quit rank rate reach react read realize
receive regret remember remove repeat reply report rescue return reveal ride rise rob ruin run save say scream
see seem sell send set shake share shock shoot show shut sit sleep smell speak spend spot stand start stay steal
stick stop succeed suggest survive take talk taste teach tell test thank think throw touch transform
trick try turn understand unbox upgrade use visit wait wake walk want warn waste watch wear win wish wonder work
worry write
"""
_RT_IRREGULAR = """
am is are was were been being has had does did done goes went gone said made knew known took taken saw seen came
thought gave given found told felt left kept began begun shown heard ran held brought wrote written sat stood lost
paid met led understood spoke spoken spent grew grown won bought sent fell fallen cut sold caught chose chosen drank
drunk ate eaten slept stole stolen hid hidden became broke broken forgot forgotten threw thrown wore worn
taught sought shook shaken rose risen rode ridden meant shot lay laid lain woke woken stuck built got gotten
"""
_RT_DOUBLE = _rt_words("get put stop drop run sit hit cut let set begin win plan shop grab quit admit forget spot "
                         "rob regret shut prefer")


def _rt_forms(v):
    """A verb's -s, -ed and -ing forms by the regular rules (irregular pasts are listed apart)."""
    if v in _RT_DOUBLE:
        st = v + v[-1]
    elif v.endswith("ie"):
        st = v[:-2] + "y"
    elif v.endswith("e") and v not in ("see", "be", "agree"):
        st = v[:-1]
    else:
        st = v
    if v.endswith("y") and v[-2:-1] not in tuple("aeiou"):
        s, ed = v[:-1] + "ies", v[:-1] + "ied"
    elif v.endswith(("s", "sh", "ch", "x", "z", "o")):
        s, ed = v + "es", v + "ed"
    else:
        s, ed = v + "s", (v + "d" if v.endswith("e") else st + "ed")
    return {v, s, ed, st + "ing"}


_RT_EN_VERBS = frozenset(f for v in _RT_VERBS.split() for f in _rt_forms(v)) | _rt_words(_RT_IRREGULAR)

# The other languages the apps ship (web/y/i18n.js LANGS): their function words, "to be / to have / to do", and the
# words every title in that language uses for "video", "official", "new", "best", "part", "today". Japanese and
# Chinese titles have no spaces, so only words that stand alone are listed for them.
_RT_OTHER = _rt_words("""
de la que el en y los se del las un por con no una su para es al lo como más mas pero sus le ya este sí si porque
esta entre cuando muy sin sobre también hasta hay donde quien desde todo nos durante todos les ni contra otros
ese eso esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho nada muchos cual poco ella estar
estas algo nosotros mi mis tú te ti tu tus ellas fue era ser son está están hace hacer hizo tiene tener ver voy vamos
va así aquí ahora hoy nuevo nueva mejor mejores peor gran grande vídeo oficial parte completo increíble cómo cuál
dónde jajaja
do da em um os na dos mas foi ao ele das tem à seu sua ou quando muito há já está eu também só pelo pela até isso depois sem
mesmo aos ter seus quem nas esse eles estão você tinha foram essa num nem suas meu às minha têm numa pelos elas havia
seja qual será nós tenho lhe deles essas esses pelas fosse dele vocês meus minhas teu tua nosso nossa dela esta
estes isto aquilo estou vai vou fazer fiz faz melhores novo nova hoje agora aqui incrível
le les des du une et à au aux ce ces cette cet il elle ils elles on nous vous je me lui leur leurs mon ma mes ton ta
tes son sa ses notre nos votre vos qui quoi dont où ne pas plus ou donc est sont était été être avoir as avons
avez ont fait faire fais vais aller suis sommes êtes pour par avec sans sur sous dans chez vers comme tout tous toute
toutes très bien aussi encore déjà jamais toujours ici là voici voilà ça cela ceci qu meilleur meilleure nouveau
nouvelle vidéo officiel officielle partie complet incroyable comment pourquoi quand aujourd hui
der die das den dem des ein eine einer eines einem einen und oder aber doch denn wenn weil dass als wie wo was wer
warum ist sind waren bin bist sein seine ihr ihre ich du er sie es wir mich mir dich dir uns euch sich nicht kein
keine auch noch schon nur mal ja nein so sehr mehr viel ganz zu zum zur im an am auf aus bei mit nach von vor über
unter um durch für gegen ohne bis habe haben hatte wird werden wurde kann können muss macht machen mache gibt
geht heute jetzt hier dort neue neuer neues besten beste offiziell teil komplett krass unglaublich
il lo gli di da tra fra ma che chi cui non più anche ancora già mai sempre molto tutto tutti tutta tutte questo
questa questi queste quello quella è sono ero sei siamo essere ho hai ha abbiamo hanno fare fatto vado della dei
delle dello degli alla alle allo nel nella nei nelle sul sulla io lui lei noi voi loro ti ci vi mio mia tuo suo
nostro oggi ora qui nuovo nuova migliore ufficiale perché dove
и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще
нет о из ему теперь когда даже ну ли если уже или ни быть был него до вас опять уж вам ведь там потом себя ничего ей
может они тут где есть надо ней для мы тебя их чем была сам без чего раз тоже себе под будет тогда кто этот того
потому этого какой совсем ним здесь этом один почти мой тем чтобы сейчас были куда всех никогда можно при после над
больше тот через эти нас про всего них какая много три эту моя хорошо свою этой перед лучше том такой им более всегда
конечно между это видео новый новая новое лучший лучшие официальный часть сегодня
і й з із зі від та ті ні але або чи вже ще теж тільки дуже він вона воно ми ви вони мені його її є була було були
бути має мають треба коли чому яка яке які цей ця ці відео нова найкращий офіційний частина сьогодні
we ze od po za lub albo czy że ten ta te tego tej tym tak jak już jeszcze też tylko bardzo jest są był była było
byli być mam mają się mnie mi ja on ona ono wy oni ich jego jej mój moja twój swój co kto gdzie kiedy dlaczego jaki
jaka jakie który która które dla przez przy pod nad bez oraz dziś teraz tutaj nowy nowa najlepszy wideo oficjalny
część cały
ve ile bir bu şu mı mu mü için gibi kadar daha çok ama fakat ya veya ki ne neden nasıl nerede kim hangi ben sen biz
siz onlar beni seni onu bana sana ona var yok değil olan oldu olarak olur ise her hiç şey bunu bunun şimdi bugün
burada yeni iyi resmi bölüm tam
yang dan di ke dari ini itu dengan untuk pada adalah dalam tidak akan juga atau ada mereka saya kamu aku kita kami
dia ia anda sudah belum bisa harus lagi saja hanya sangat lebih paling karena jadi tapi tetapi kalau jika apa siapa
kapan dimana mengapa kenapa bagaimana sini sana nya resmi baru terbaik bagian hari sekarang
và của là có không được cho với một các những trong này khi đã để người thì như từ đến ra vào lại cũng rất nhiều
nhưng hay hoặc nào gì sao tại vì nên mà đó đây ở trên dưới sẽ đang bị bạn tôi anh chị mình chúng họ nó chính
thức mới nhất phần tập hôm nay làm đi về xem
का के की है हैं को में से पर और या भी तो ही यह वह ये वो एक था थे थी हो कि जो क्या कैसे क्यों कब मैं हम तुम आप अब आज
এবং ও এই সেই যে কি না আর বা কিন্তু তার আমি তুমি আপনি আমরা সে তারা হয় হবে ছিল করে জন্য থেকে সাথে নতুন সেরা আজ
في من على إلى عن مع هذا هذه ذلك التي الذي هو هي هم أنا أنت نحن ما لا لم لن كان كانت يكون قد كل بعد قبل أو ثم أن إن
لكن حتى عند بين كيف لماذا متى أين هل جدا اليوم الآن جديد أفضل فيديو رسمي جزء كامل
하다 했다 해서 해요 했어요 하고 하면 했던 해봤다 해봄 있다 없다 있어 없어 된다 됐다 보다 봤다 보는 보고 가는 가고 갔다
오는 왔다 그냥 이거 그거 저거 이건 그건 우리 내가 제가 이렇게 그렇게 어떻게 무엇 누가 언제 어디 모든 다시 처음 마지막
다음 지금 최고 최초 완전 대박 레전드 충격 역대급 근황 쇼츠 숏츠 구독 좋아요 알림 공식 영상 라이브 풀버전 하이라이트
모음 최신 오늘 이번 그리고 진짜 너무 정말 가장
公式 動画 最新 まとめ 今日 視聴 官方 视频 完整版 合集 高清 今天 我们 你们 他们 这个 那个 什么 怎么 为什么 一个 可以
没有 就是 真的
""")

# Words a rule above would catch that people do follow as topics: kept whatever the lists say.
REC_TOPIC_KEEP = _rt_words("""
animation archery architecture astronomy birds bonsai bouldering calligraphy chemistry chess coffee cycling dance
electronics embroidery geology guitar history insects juggling languages magic mathematics origami parkour photography
physics piano poetry pottery puzzles robotics sculpture synthesizers tea trains typography volcanoes yoga
gaming cooking fishing hunting camping hiking climbing running racing driving riding flying sailing surfing skating
skiing snowboarding swimming diving boxing wrestling training lifting bodybuilding dancing singing rapping drawing
painting building programming coding hacking trading investing gardening farming knitting sewing baking brewing
woodworking metalworking welding shooting learning reading writing filmmaking songwriting producing mixing mastering
djing beatmaking speedrun speedrunning modding unboxing cleaning shopping spotting watches news
""")

# Hashtag spam glued onto a word (#minecraftshorts, #viralvideo, #fypシ): the whole key says nothing on its own.
_RT_SPAM = re.compile(r"^(?:shorts|viral|fyp|foryou|ytshorts|subscribe)|"
                       r"(?:shorts|viral|fyp|foryou|foryoupage|trending|reels|shortsfeed|shortvideo|tiktok)$")
# Years, resolutions, frame rates, sizes, episode and season numbers, times: 2024, 1080p, 4k, 60fps, s01e02, 10x, 3am.
# Not decades (90s), 3d, 4x4, e3, f1, v8, ps5: those are things people follow.
_RT_NUMBERISH = re.compile(r"\d+(?:st|nd|rd|th|k|p|fps|hz|x|m|mb|gb|tb|kg|km|lb|lbs|min|mins|h|hr|hrs|am|pm)?"
                            r"|s\d{1,2}e\d{1,3}|s\d{1,2}|ep\d{1,4}")


def rec_word_junk(w):
    """Whether one word says nothing about what a video is about."""
    w = w.strip("'’`-_.:")
    if len(w) < 2 or w in REC_TOPIC_KEEP:          # (a title's words are 2 letters or more already: 1 is no word of it)
        return False
    if w in _RT_EN or w in _RT_EN_VERBS or w in _RT_OTHER or w in REC_GENERIC or w in REC_STOP:
        return True
    if _RT_NUMBERISH.fullmatch(w) or all(unicodedata.category(c) == "Nd" for c in w):
        return True
    return bool(_RT_SPAM.search(w))


def rec_topic_junk(key):
    """Whether a profile key is no topic: a word or a phrase (a multi-word tag) whose every word is junk. Genres,
    and keys that aren't text, aren't judged here."""
    if not isinstance(key, str) or key.startswith("genre:"):
        return False
    words = [w for w in re.split(r"[\s/|,+&]+", key.lower()) if w]
    return not words or all(rec_word_junk(w) for w in words)
