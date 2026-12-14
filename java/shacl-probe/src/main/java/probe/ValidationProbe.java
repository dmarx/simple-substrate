package probe;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.function.Consumer;
import org.eclipse.rdf4j.common.transaction.IsolationLevels;
import org.eclipse.rdf4j.model.*;
import org.eclipse.rdf4j.model.impl.SimpleValueFactory;
import org.eclipse.rdf4j.model.vocabulary.*;
import org.eclipse.rdf4j.repository.sail.*;
import org.eclipse.rdf4j.rio.RDFFormat;
import org.eclipse.rdf4j.sail.nativerdf.NativeStore;
import org.eclipse.rdf4j.sail.shacl.*;
import org.eclipse.rdf4j.sail.shacl.ShaclSail.TransactionSettings.ValidationApproach;

public final class ValidationProbe implements AutoCloseable {
    static final String EX="https://example.invalid/substrate/";
    static final ValueFactory VF=SimpleValueFactory.getInstance();
    static final IRI ACTIVE=VF.createIRI(EX+"active"), SUPPORTS=VF.createIRI(EX+"supports"),
        CLAIM=VF.createIRI(EX+"Claim"), ACTIVE_CLAIM=VF.createIRI(EX+"ActiveClaim"),
        EVIDENCE=VF.createIRI(EX+"Evidence"), SHAPE=VF.createIRI(EX+"SupportShape");
    static final Literal TRUE=VF.createLiteral(true), FALSE=VF.createLiteral(false);
    static final String QUERY="PREFIX ex: <"+EX+"> PREFIX rdf: <"+RDF.NAMESPACE+"> "+
        "SELECT DISTINCT ?c WHERE { ?c rdf:type ex:ActiveClaim . FILTER NOT EXISTS { "+
        "?c ex:supports ?e . ?e rdf:type ex:Evidence ; ex:active true . } }";
    final SailRepository repo;
    final Path directory;
    ValidationProbe(Path directory,boolean initialize) throws IOException {
        this.directory=directory;
        ShaclSail sail=new ShaclSail(new NativeStore(directory.toFile(),"spoc,posc,opsc"));
        // Disable entailment and extensions to match the existing fixture.
        sail.setRdfsSubClassReasoning(false);
        sail.setSerializableValidation(true);
        sail.setValidationResultsLimitTotal(-1);
        sail.setValidationResultsLimitPerConstraint(-1);
        repo=new SailRepository(sail);
        repo.init();
        if(initialize) {
            try(var c=repo.getConnection();var in=ValidationProbe.class.getResourceAsStream("/claim-shape.ttl")) {
                c.begin(IsolationLevels.SNAPSHOT,ValidationApproach.Bulk);
                c.add(Objects.requireNonNull(in),EX,RDFFormat.TURTLE,RDF4J.SHACL_SHAPE_GRAPH);
                c.commit();
            }
        }
    }
    static IRI node(String id) {return VF.createIRI(EX+"object/"+id);}
    static void claim(SailRepositoryConnection c,String id,boolean active) {
        c.add(node(id),RDF.TYPE,CLAIM);
        if(active)c.add(node(id),RDF.TYPE,ACTIVE_CLAIM);
        c.add(node(id),ACTIVE,VF.createLiteral(active));
    }
    static void evidence(SailRepositoryConnection c,String id,boolean active) {
        c.add(node(id),RDF.TYPE,EVIDENCE);
        c.add(node(id),ACTIVE,VF.createLiteral(active));
    }
    static void support(SailRepositoryConnection c,String s,String o) {c.add(node(s),SUPPORTS,node(o));}
    static void toggle(SailRepositoryConnection c,String id,boolean active) {
        c.remove(node(id),ACTIVE,null);
        c.add(node(id),ACTIVE,VF.createLiteral(active));
    }
    static void require(boolean condition,String message) {
        if(!condition)throw new AssertionError(message);
    }
    static Set<String> query(SailRepositoryConnection c) {
        Set<String> found=new TreeSet<>();
        try(var rows=c.prepareTupleQuery(QUERY).evaluate()) {
            while(rows.hasNext())found.add(rows.next().getValue("c").stringValue());
        }
        return found;
    }
    static Set<String> report(Model model) {
        require(model.filter(null,RDF4J.TRUNCATED,TRUE).isEmpty(),"truncated validation report");
        Set<String> found=new TreeSet<>();
        for(Resource r:model.filter(null,RDF.TYPE,SHACL.VALIDATION_RESULT).subjects()) {
            // The fixture has exactly one property shape and one component.
            require(model.contains(r,SHACL.SOURCE_SHAPE,SHAPE),"unexpected shape: "+model.filter(r,SHACL.SOURCE_SHAPE,null));
            require(model.contains(r,SHACL.SOURCE_CONSTRAINT_COMPONENT,SHACL.QUALIFIED_MIN_COUNT_CONSTRAINT_COMPONENT),"unexpected component");
            for(Value focus:model.filter(r,SHACL.FOCUS_NODE,null).objects())found.add(focus.stringValue());
        }
        require(model.contains(null,SHACL.CONFORMS,VF.createLiteral(found.isEmpty())),"report conformance mismatch");
        return found;
    }
    static ShaclSailValidationException validation(Throwable e) {
        for(Throwable t=e;t!=null;t=t.getCause())if(t instanceof ShaclSailValidationException v)return v;
        return null;
    }
    Set<String> current() {try(var c=repo.getConnection()){return query(c);}}
    Set<String> fullReport() {
        try(var c=repo.getConnection()) {
            c.begin(IsolationLevels.SNAPSHOT,ValidationApproach.Bulk);
            var report=((ShaclSailConnection)c.getSailConnection()).revalidate().asModel();
            var found=report(report);
            c.rollback();
            return found;
        }
    }
    void permissive(Consumer<SailRepositoryConnection> change) {
        try(var c=repo.getConnection()) {
            c.begin(IsolationLevels.SNAPSHOT,ValidationApproach.Disabled);
            change.accept(c);c.commit();
        }
    }
    record Sample(boolean accepted, int findings,int reported,int missing,double stageMs,double oracleMs,double commitMs,double reportMs) {}
    Sample checked(ValidationApproach mode,Consumer<SailRepositoryConnection> change,Set<String> expected) {
        // Separate staging, independent candidate SPARQL oracle, commit attempt,
        // and report extraction. Rollback is not timed. Oracle runs before
        // commit in both arms, so it may warm their caches.
        Set<String> before=current();
        require(before.isEmpty(),"strict baseline must conform");
        try(var c=repo.getConnection()) {
            long start=System.nanoTime();
            c.begin(IsolationLevels.SNAPSHOT,mode);
            change.accept(c);
            double stage=ms(start);
            start=System.nanoTime();
            Set<String> want=query(c);
            double oracle=ms(start);
            require(want.equals(expected),"candidate oracle mismatch "+want+" vs "+expected);
            start=System.nanoTime();
            try {
                c.commit();
            } catch(RuntimeException e) {
                double commit=ms(start);
                var failure=validation(e);
                if(failure==null)throw e;
                start=System.nanoTime();
                Set<String> actual=report(failure.validationReportAsModel());
                double reportMs=ms(start);
                require(!want.isEmpty(),"valid candidate incorrectly rejected");
                require(!actual.isEmpty() && want.containsAll(actual),
                    "unexpected or missing-all validation witnesses: "+actual+" vs "+want);
                // Decision correctness is distinct from complete diagnostics.
                // Preserve incomplete reports as observed discrepancies, not
                // as successful report equivalence.
                if(!actual.equals(want)) {
                    Set<String> missing=new TreeSet<>(want);
                    missing.removeAll(actual);
                    System.out.printf("RDF4J_REPORT_GAP mode=%s expected=%s reported=%s missing=%s%n",
                        mode,want,actual,missing);
                }
                if(c.isActive())c.rollback();
                require(current().equals(before),"failed commit leaked findings");
                return new Sample(false,want.size(),actual.size(),want.size()-actual.size(),stage,oracle,commit,reportMs);
            }
            double commit=ms(start);
            require(want.isEmpty(),"invalid transaction committed");
            require(current().isEmpty(),"committed graph invalid");
            return new Sample(true,0,0,0,stage,oracle,commit,0);
        }
    }
    void load(int claims,int evidence) {
        require(claims>=evidence && evidence>=2,"invalid dimensions");
        try(var c=repo.getConnection()) {
            c.begin(IsolationLevels.SNAPSHOT,ValidationApproach.Bulk);
            for(int i=0;i<claims;i++) {
                claim(c,"c"+i,true);
                support(c,"c"+i,"e"+(i%evidence));
            }
            for(int i=0;i<evidence;i++) {
                evidence(c,"e"+i,true);
                support(c,"c"+i,"e"+((i+1)%evidence));
            }
            c.commit();
        }
        require(current().isEmpty(),"invalid initial graph");
    }
    long dataCount() {
        try(var c=repo.getConnection()) {return c.size((Resource)null);}
    }
    @Override public void close(){repo.shutDown();}
    static double ms(long tick){return (System.nanoTime()-tick)/1e6;}
    static String json(Sample s) {
        return String.format(Locale.ROOT,
            "{\"accepted\":%s,\"findings\":%d,\"reported\":%d,\"missing\":%d,\"stage_ms\":%.6f,\"oracle_ms\":%.6f,\"commit_ms\":%.6f,\"report_ms\":%.6f}",
            s.accepted(),s.findings(),s.reported(),s.missing(),s.stageMs(),s.oracleMs(),s.commitMs(),s.reportMs());
    }
    public static void main(String[] args) throws Exception {
        int claims=args.length>0?Integer.parseInt(args[0]):40000;
        int evidence=args.length>1?Integer.parseInt(args[1]):10000;
        int edits=args.length>2?Integer.parseInt(args[2]):20;
        require(edits>0 && edits%2==0,"positive even edits");
        Path root=Files.createTempDirectory("rdf4j-probe-");
        int incompleteReports=0;
        try {
            // Counterbalanced order across two fresh databases. Identical
            // candidate changes: one valid redundant support insertion or
            // removal; one rejected loss of a qualifying evidence object.
            for(int rep=0;rep<2;rep++) {
                Path dir=Files.createDirectory(root.resolve("rep"+rep));
                long start=System.nanoTime();
                try(var p=new ValidationProbe(dir,true)) {
                    p.load(claims,evidence);
                    double load=ms(start);
                    require(p.dataCount()==4L*claims+3L*evidence,"unexpected quad count");
                    System.out.printf(Locale.ROOT,"RDF4J_INIT {\"rep\":%d,\"nodes\":%d,\"edges\":%d,\"quads\":%d,\"load_ms\":%.6f}%n",
                        rep,claims+evidence,claims+evidence,p.dataCount(),load);
                    var modes=rep==0?List.of(ValidationApproach.Auto,ValidationApproach.Bulk):List.of(ValidationApproach.Bulk,ValidationApproach.Auto);
                    for(int i=0;i<edits/2;i++) {
                        final int e=i%evidence;
                        final String id="e"+e;
                        final String c="c"+(e+evidence);
                        // Nonempty loss set for the regular graph, computed
                        // independently from workload construction.
                        Set<String> expected=new TreeSet<>();
                        for(int k=e+evidence;k<claims;k+=evidence)expected.add(node("c"+k).stringValue());
                        require(!expected.isEmpty(),"need claims > evidence for scale run");
                        for(var mode:modes) {
                            Sample invalid=p.checked(mode,x->toggle(x,id,false),expected);
                            require(!invalid.accepted(),"expected rejection");
                            if(invalid.missing()>0)incompleteReports++;
                            // Same mutation restored to baseline before next
                            // mode: a redundant edge on an already-supported root.
                            String source=c;
                            String extra="e"+((e+1)%evidence);
                            Sample valid=p.checked(mode,x->support(x,source,extra),Set.of());
                            require(valid.accepted(),"expected acceptance");
                            p.permissive(x->x.remove(node(source),SUPPORTS,node(extra)));
                            require(p.current().isEmpty(),"restore baseline failed");
                            System.out.printf(Locale.ROOT,"RDF4J_SAMPLE {\"rep\":%d,\"edit\":%d,\"mode\":\"%s\",\"invalid\":%s,\"valid\":%s}%n",rep,i,mode,json(invalid),json(valid));
                        }
                    }
                    // Advisory mode: persistent invalid state, full report,
                    // repair, full report. Not an incremental findings cache.
                    p.permissive(x->toggle(x,"e0",false));
                    Set<String> invalid=p.current();
                    require(!invalid.isEmpty(),"nonempty advisory fixture");
                    long tick=System.nanoTime();
                    require(p.fullReport().equals(invalid),"advisory report mismatch");
                    double invalidMs=ms(tick);
                    p.permissive(x->toggle(x,"e0",true));
                    tick=System.nanoTime();
                    require(p.fullReport().isEmpty(),"repair report mismatch");
                    System.out.printf(Locale.ROOT,"RDF4J_ADVISORY {\"rep\":%d,\"findings\":%d,\"invalid_full_ms\":%.6f,\"repaired_full_ms\":%.6f}%n",rep,invalid.size(),invalidMs,ms(tick));
                }
                try(var reopened=new ValidationProbe(dir,false)) {
                    require(reopened.current().isEmpty(),"reopen state mismatch");
                    require(reopened.fullReport().isEmpty(),"reopen shape mismatch");
                    require(reopened.dataCount()==4L*claims+3L*evidence,"reopen count mismatch");
                }
            }
            System.out.printf("RDF4J_COMPLETE {\"decision_mismatches\":0,\"incomplete_rejection_reports\":%d,\"repetitions\":2}%n",incompleteReports);
        } finally {
            try(var paths=Files.walk(root)){for(var path:paths.sorted(Comparator.reverseOrder()).toList())Files.deleteIfExists(path);}
        }
    }
}
