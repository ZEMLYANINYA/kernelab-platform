"""Fail-closed database layer of the publication guard.

Anything that changes what an anonymous visitor can read must carry a
transaction-local ticket (kernelab.ticket) issued by publication.services.
This covers ORM saves, queryset updates, bulk actions, management commands and
raw SQL from the application. It does not protect against a party that can run
DDL or set the ticket itself (the database owner or trusted server code).
"""
from django.db import migrations

SQL = r"""
CREATE FUNCTION kl_ticket() RETURNS text LANGUAGE sql AS
$$ SELECT coalesce(current_setting('kernelab.ticket', true), '') $$;

CREATE FUNCTION kl_refuse(what text) RETURNS void LANGUAGE plpgsql AS
$$ BEGIN RAISE EXCEPTION 'kernelab_guard: %', what USING ERRCODE = 'insufficient_privilege'; END $$;

CREATE FUNCTION kl_guard_page() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t text := kl_ticket();
BEGIN
  IF t = 'maintenance' THEN
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
  END IF;
  IF TG_OP = 'DELETE' THEN
    IF OLD.live OR OLD.first_published_at IS NOT NULL THEN
      PERFORM kl_refuse('published or previously published pages cannot be deleted');
    END IF;
    IF t <> 'delete_draft:' || OLD.id THEN PERFORM kl_refuse('draft deletion needs break-glass'); END IF;
    RETURN OLD;
  END IF;
  IF NEW.expire_at IS NOT NULL OR NEW.go_live_at IS NOT NULL OR NEW.expired THEN
    PERFORM kl_refuse('scheduled publishing and expiry are disabled');
  END IF;
  IF TG_OP = 'INSERT' THEN
    IF NEW.alias_of_id IS NOT NULL THEN PERFORM kl_refuse('alias pages are disabled'); END IF;
    IF NEW.depth > 1 AND (NEW.live OR NEW.first_published_at IS NOT NULL OR NEW.live_revision_id IS NOT NULL) THEN
      PERFORM kl_refuse('a page cannot be created already published');
    END IF;
    RETURN NEW;
  END IF;
  IF NEW.alias_of_id IS DISTINCT FROM OLD.alias_of_id THEN PERFORM kl_refuse('alias pages are disabled'); END IF;
  IF (OLD.live OR OLD.first_published_at IS NOT NULL)
     AND ROW(NEW.slug, NEW.url_path, NEW.path, NEW.depth, NEW.locale_id)
         IS DISTINCT FROM ROW(OLD.slug, OLD.url_path, OLD.path, OLD.depth, OLD.locale_id) THEN
    PERFORM kl_refuse('a published page cannot be moved or change its route');
  END IF;
  IF OLD.first_published_at IS NOT NULL AND NEW.first_published_at IS DISTINCT FROM OLD.first_published_at THEN
    IF NEW.first_published_at IS NULL THEN PERFORM kl_refuse('publication history cannot be erased'); END IF;
    -- Wagtail republishes a millisecond-truncated copy from the revision: keep the original.
    NEW.first_published_at := OLD.first_published_at;
  END IF;
  IF OLD.live AND NOT NEW.live THEN
    IF t <> 'withdraw:' || OLD.id THEN PERFORM kl_refuse('removing a live page requires withdraw'); END IF;
  ELSIF NEW.live THEN
    IF ROW(NEW.live, NEW.title, NEW.slug, NEW.url_path, NEW.path, NEW.live_revision_id, NEW.content_type_id,
           NEW.translation_key, NEW.first_published_at, NEW.last_published_at, NEW.show_in_menus,
           NEW.seo_title, NEW.search_description)
       IS DISTINCT FROM
       ROW(OLD.live, OLD.title, OLD.slug, OLD.url_path, OLD.path, OLD.live_revision_id, OLD.content_type_id,
           OLD.translation_key, OLD.first_published_at, OLD.last_published_at, OLD.show_in_menus,
           OLD.seo_title, OLD.search_description)
       AND t <> 'publish:' || OLD.id THEN
      PERFORM kl_refuse('public content changes only through an approved publication');
    END IF;
  ELSIF NEW.first_published_at IS DISTINCT FROM OLD.first_published_at THEN
    PERFORM kl_refuse('publication history cannot be set directly');
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER kl_guard_page BEFORE INSERT OR UPDATE OR DELETE ON wagtailcore_page
  FOR EACH ROW EXECUTE FUNCTION kl_guard_page();

-- Type-specific tables hold the public body text.
CREATE FUNCTION kl_guard_content() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t text := kl_ticket(); pid bigint; p record;
BEGIN
  IF t = 'maintenance' THEN
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
  END IF;
  IF TG_OP = 'DELETE' THEN pid := OLD.page_ptr_id; ELSE pid := NEW.page_ptr_id; END IF;
  SELECT live, first_published_at INTO p FROM wagtailcore_page WHERE id = pid;
  IF TG_OP = 'DELETE' THEN
    IF p.live OR p.first_published_at IS NOT NULL OR t <> 'delete_draft:' || pid THEN
      PERFORM kl_refuse('page content cannot be deleted');
    END IF;
    RETURN OLD;
  END IF;
  IF p.live AND t <> 'publish:' || pid THEN
    IF TG_OP = 'INSERT' THEN PERFORM kl_refuse('live content cannot be inserted');
    ELSIF NEW IS DISTINCT FROM OLD THEN PERFORM kl_refuse('live content changes only through an approved publication');
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER kl_guard_content BEFORE INSERT OR UPDATE OR DELETE ON cms_homepage
  FOR EACH ROW EXECUTE FUNCTION kl_guard_content();
CREATE TRIGGER kl_guard_content BEFORE INSERT OR UPDATE OR DELETE ON cms_articlepage
  FOR EACH ROW EXECUTE FUNCTION kl_guard_content();

-- Privacy restrictions and uploads are unsupported in this spike.
CREATE FUNCTION kl_guard_disabled() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM kl_refuse(TG_TABLE_NAME || ' is disabled in this spike'); RETURN NULL; END $$;
CREATE TRIGGER kl_no_privacy BEFORE INSERT OR UPDATE ON wagtailcore_pageviewrestriction
  FOR EACH ROW EXECUTE FUNCTION kl_guard_disabled();
CREATE TRIGGER kl_no_images BEFORE INSERT OR UPDATE ON wagtailimages_image
  FOR EACH ROW EXECUTE FUNCTION kl_guard_disabled();
CREATE TRIGGER kl_no_documents BEFORE INSERT OR UPDATE ON wagtaildocs_document
  FOR EACH ROW EXECUTE FUNCTION kl_guard_disabled();

-- Site and locale rows decide which URL serves which page.
CREATE FUNCTION kl_guard_routes() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF NEW IS NOT DISTINCT FROM OLD THEN RETURN NEW; END IF;
  END IF;
  IF kl_ticket() <> 'maintenance' THEN PERFORM kl_refuse(TG_TABLE_NAME || ' routes are fixed'); END IF;
  IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER kl_guard_routes BEFORE INSERT OR UPDATE OR DELETE ON wagtailcore_site
  FOR EACH ROW EXECUTE FUNCTION kl_guard_routes();
CREATE TRIGGER kl_guard_routes BEFORE UPDATE OR DELETE ON wagtailcore_locale
  FOR EACH ROW EXECUTE FUNCTION kl_guard_routes();

-- Revisions are immutable, so approving a revision id approves exact content.
CREATE FUNCTION kl_guard_revision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF ROW(NEW.content::text, NEW.object_id, NEW.content_type_id, NEW.base_content_type_id, NEW.created_at)
     IS DISTINCT FROM
     ROW(OLD.content::text, OLD.object_id, OLD.content_type_id, OLD.base_content_type_id, OLD.created_at) THEN
    PERFORM kl_refuse('revisions are immutable');
  END IF;
  IF NEW.user_id IS DISTINCT FROM OLD.user_id AND NEW.user_id IS NOT NULL THEN
    PERFORM kl_refuse('revision authorship cannot be reassigned');
  END IF;
  IF NEW.approved_go_live_at IS NOT NULL THEN PERFORM kl_refuse('scheduled publishing is disabled'); END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER kl_guard_revision BEFORE UPDATE ON wagtailcore_revision
  FOR EACH ROW EXECUTE FUNCTION kl_guard_revision();

CREATE FUNCTION kl_record_author() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.base_content_type_id IN
     (SELECT id FROM django_content_type WHERE app_label = 'wagtailcore' AND model = 'page') THEN
    INSERT INTO publication_revisionauthor (page_id, revision_id, user_id)
    VALUES (NEW.object_id::bigint, NEW.id, NEW.user_id);
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER kl_record_author AFTER INSERT ON wagtailcore_revision
  FOR EACH ROW EXECUTE FUNCTION kl_record_author();

CREATE FUNCTION kl_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM kl_refuse(TG_TABLE_NAME || ' is append-only'); RETURN NULL; END $$;
CREATE TRIGGER kl_append_only BEFORE UPDATE OR DELETE ON publication_revisionauthor
  FOR EACH ROW EXECUTE FUNCTION kl_append_only();
CREATE TRIGGER kl_append_only BEFORE UPDATE OR DELETE ON publication_approval
  FOR EACH ROW EXECUTE FUNCTION kl_append_only();
CREATE TRIGGER kl_append_only BEFORE UPDATE OR DELETE ON publication_auditevent
  FOR EACH ROW EXECUTE FUNCTION kl_append_only();
"""

REVERSE = r"""
DROP FUNCTION kl_guard_page(), kl_guard_content(), kl_guard_disabled(), kl_guard_routes(),
  kl_guard_revision(), kl_record_author(), kl_append_only() CASCADE;
DROP FUNCTION kl_refuse(text), kl_ticket();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("publication", "0001_initial"),
        ("cms", "0002_remove_wagtail_defaults"),
        ("wagtailcore", "__latest__"),
        ("wagtailimages", "__latest__"),
        ("wagtaildocs", "__latest__"),
        ("contenttypes", "__latest__"),
    ]
    operations = [migrations.RunSQL(SQL, REVERSE)]
