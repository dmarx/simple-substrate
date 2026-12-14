package probe;

import java.nio.file.Path;
import java.util.Set;
import java.util.concurrent.*;
import org.eclipse.rdf4j.common.transaction.IsolationLevels;
import org.eclipse.rdf4j.model.vocabulary.RDF;
import org.eclipse.rdf4j.sail.shacl.ShaclSail.TransactionSettings.ValidationApproach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;
import static probe.ValidationProbe.*;

class ValidationProbeTest {
    @TempDir Path directory;

    @Test void rejectedCandidateAndAdvisoryRepair() throws Exception {
        try(var p=new ValidationProbe(directory,true)) {
            p.load(12,3);
            var expected=Set.of(node("c3").stringValue(),node("c6").stringValue(),node("c9").stringValue());
            for(var mode: new ValidationApproach[]{ValidationApproach.Auto,ValidationApproach.Bulk}) {
                var result=p.checked(mode,c->toggle(c,"e0",false),expected);
                assertFalse(result.accepted());
                assertEquals(3,result.findings());
                assertEquals(3,result.reported()+result.missing());
                assertTrue(p.current().isEmpty());
                try(var c=p.repo.getConnection()) {
                    assertTrue(c.hasStatement(node("e0"),ACTIVE,TRUE,false));
                    assertFalse(c.hasStatement(node("e0"),ACTIVE,FALSE,false));
                }
                assertFalse(p.checked(mode,c->claim(c,"new",true),Set.of(node("new").stringValue())).accepted());
                assertTrue(p.checked(mode,c->{claim(c,"new",true);support(c,"new","e0");},Set.of()).accepted());
                p.permissive(c->c.remove(node("new"),null,null));
            }
            p.permissive(c->toggle(c,"e0",false));
            assertEquals(expected,p.current());
            assertEquals(expected,p.fullReport());
            p.permissive(c->toggle(c,"e0",true));
            assertTrue(p.fullReport().isEmpty());
        }
        try(var p=new ValidationProbe(directory,false)){
            assertTrue(p.fullReport().isEmpty());
            assertEquals(57,p.dataCount());
        }
    }

    @Test void missingToPresentAndRetiredTargets() throws Exception {
        try(var p=new ValidationProbe(directory,true)) {
            p.permissive(c->{claim(c,"a",true);evidence(c,"e",false);support(c,"a","e");});
            assertEquals(Set.of(node("a").stringValue()),p.fullReport());
            p.permissive(c->toggle(c,"e",true));
            assertTrue(p.fullReport().isEmpty());
            assertFalse(p.checked(ValidationApproach.Auto,c->c.remove(node("a"),SUPPORTS,node("e")),Set.of(node("a").stringValue())).accepted());
            assertTrue(p.checked(ValidationApproach.Auto,c->{
                c.remove(node("a"),RDF.TYPE,ACTIVE_CLAIM);
                c.remove(node("a"),SUPPORTS,node("e"));
            },Set.of()).accepted());
            assertTrue(p.fullReport().isEmpty());
            p.permissive(c->c.add(node("a"),RDF.TYPE,ACTIVE_CLAIM));
            assertEquals(Set.of(node("a").stringValue()),p.fullReport());
        }
    }

    @Test void competingRemovalsCannotBothCommit() throws Exception {
        try(var p=new ValidationProbe(directory,true)){
            p.permissive(c->{claim(c,"a",true);evidence(c,"e",true);evidence(c,"f",true);support(c,"a","e");support(c,"a","f");});
            assertTrue(p.fullReport().isEmpty());
            var barrier=new CyclicBarrier(2);
            var pool=Executors.newFixedThreadPool(2);
            try {
                Callable<String> left=remove(p,barrier,"e");
                Callable<String> right=remove(p,barrier,"f");
                var l=pool.submit(left);var r=pool.submit(right);
                var outcomes=Set.of(l.get(45,TimeUnit.SECONDS),r.get(45,TimeUnit.SECONDS));
                assertTrue(outcomes.contains("committed"));
                assertTrue(outcomes.contains("validation-rejected")||outcomes.contains("conflict"),outcomes.toString());
                assertTrue(p.current().isEmpty());
                assertTrue(p.fullReport().isEmpty());
                System.out.println("RDF4J_CONCURRENT "+outcomes);
            } finally {pool.shutdownNow();}
        }
    }
    private Callable<String> remove(ValidationProbe p,CyclicBarrier barrier,String id) {
        return ()->{
            try(var c=p.repo.getConnection()){
                c.begin(IsolationLevels.SNAPSHOT,ValidationApproach.Auto);
                assertTrue(c.hasStatement(node("a"),SUPPORTS,node("e"),false));
                assertTrue(c.hasStatement(node("a"),SUPPORTS,node("f"),false));
                barrier.await(10,TimeUnit.SECONDS);
                try {
                    c.remove(node("a"),SUPPORTS,node(id));c.commit();return "committed";
                }catch(RuntimeException e) {
                    if(c.isActive())c.rollback();
                    if(validation(e)!=null)return "validation-rejected";
                    for(Throwable t=e;t!=null;t=t.getCause())
                        if(t.getClass().getSimpleName().contains("Conflict"))return "conflict";
                    throw e;
                }
            }
        };
    }
}
